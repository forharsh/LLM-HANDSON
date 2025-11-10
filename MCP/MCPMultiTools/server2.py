# server.py
# ==========================================================
# Purpose:
#   A compact "MultiTool" MCP server with a companion REST API
#   (FastAPI façade). It exposes:
#     - CSV tools: preview + grouped aggregations
#     - SQLite read-only querying
#     - Web search via DuckDuckGo (HTML scrape)
#     - Web/news search via Tavily API
#     - A tiny guarded Python eval for math expressions
#
# Teaches:
#   - Registering pure-Python functions as MCP tools
#   - Robust path resolution (relative to this file)
#   - Defensive error handling that always returns JSON
#   - Running both REST and MCP side-by-side
# ==========================================================

from fastmcp import FastMCP
from typing import List, Dict, Any, Optional
import csv, json, os, re, sqlite3, math, requests
from pathlib import Path

# === FASTMCP SERVER (protocol) ===
# Create the MCP server instance. We pass `stateless_http=True` later in mcp.run().

mcp = FastMCP(name="MultiToolServer")  # pass stateless_http at run()

# ----------------------------------------------------------
# Path helpers: resolve relative paths against this file's folder
# ----------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent

def resolve_path(p: str) -> Path:
    """
    Normalize any file path:
    - Expands '~' to the user's home folder
    - Keeps absolute paths unchanged
    - Makes relative paths relative to this script's directory
    """
    pth = Path(os.path.expanduser(p))
    if not pth.is_absolute():
        pth = (BASE_DIR / pth).resolve()
    return pth

# ----------------------------------------------------------
# CSV helpers (internal)
# ----------------------------------------------------------
def _load_csv(file_path: str, max_rows: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Load a CSV into a list of dicts with DictReader.
    - max_rows allows quick "peek" without loading entire file.
    - Raises FileNotFoundError (callers convert to JSON error).
    """
    p = resolve_path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"CSV not found: {p}")
    rows: List[Dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            rows.append(row)
            if max_rows and i + 1 >= max_rows:
                break
    return rows

# ----------------------------------------------------------
# TOOL IMPLEMENTATIONS (pure Python functions)
# ----------------------------------------------------------
def csv_preview_impl(file_path: str, n: int = 5) -> Dict[str, Any]:
    """
    Return the header and first n rows of a CSV.
    Never throws; returns {"error": "..."} on failure.
    """
    try:
        rows = _load_csv(file_path, max_rows=n)
        header = list(rows[0].keys()) if rows else []
        print(f"[csv_preview] cwd={os.getcwd()} file={resolve_path(file_path)} rows={len(rows)}")
        return {"header": header, "rows": rows}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

def csv_agg_impl(file_path: str, group_by: str, agg_spec: Dict[str, str]) -> Dict[str, Any]:
    """
    Group rows by `group_by` and compute aggregations per group.
    - agg_spec: e.g. {"Revenue":"sum","Quantity":"mean"}
    Returns {"groups": [ {group_by: <key>, <col>: <value>, ...}, ... ]}
    """
    try:
        rows = _load_csv(file_path)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

    def to_float(x):
        try: return float(x)
        except: return None

    groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        key = r.get(group_by, "")
        groups.setdefault(key, []).append(r)

    result = []
    for key, grp in groups.items():
        out = {group_by: key}
        for col, fn in agg_spec.items():
            vals = [to_float(g.get(col)) for g in grp]
            vals = [v for v in vals if v is not None]
            if not vals:
                out[col] = None
                continue
            if fn == "sum": out[col] = sum(vals)
            elif fn == "mean": out[col] = sum(vals) / len(vals)
            elif fn == "min": out[col] = min(vals)
            elif fn == "max": out[col] = max(vals)
            elif fn in ("count", "len"): out[col] = len(vals)
            else: out[col] = None
        result.append(out)

    print(f"[csv_agg]   cwd={os.getcwd()} file={resolve_path(file_path)} groups={len(result)}")
    return {"groups": result}

def db_query_impl(db_path: str, sql: str) -> Dict[str, Any]:
    """
    Execute a read-only SQL query on a SQLite database file.
    Safety:
    - Reject obvious mutating/schema statements via regex guard.
    - This is a teaching guard (not a hardened sandbox).
    """

    if re.search(r"\b(insert|update|delete|drop|alter|create|attach|pragma)\b", sql, re.I):
        return {"error": "Write or schema-changing queries are not allowed."}

    p = resolve_path(db_path)
    if not p.exists():
        return {"error": f"DB not found: {p}"}

    try:
        conn = sqlite3.connect(str(p))
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        print(f"[db_query]  cwd={os.getcwd()} db={p} rows={len(rows)}")
        return {"columns": cols, "rows": rows}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    finally:
        try: conn.close()
        except: pass

def duckduckgo_search_impl(query: str, max_results: int = 5) -> Dict[str, Any]:
    """
    Lightweight search using DuckDuckGo's HTML endpoint.
    Scrapes top result titles/snippets. Good for demos; not production-grade.
    """
    url = "https://duckduckgo.com/html/"
    try:
        r = requests.post(url, data={"q": query}, timeout=10)
        if r.status_code != 200:
            return {"error": f"HTTP {r.status_code}"}
        import re as _re
        items = _re.findall(r'<a rel="nofollow" class="result__a".*?>(.*?)</a>', r.text)
        snippets = [_re.sub("<.*?>", "", t) for t in items][:max_results]
        return {"results": snippets}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

def tavily_search_impl(query: str, max_results: int = 5) -> Dict[str, Any]:
    """
    Tavily API search (news/web). Requires TAVILY_API_KEY in environment.
    Returns Tavily's JSON response or {"error": "..."}.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return {"error": "Missing TAVILY_API_KEY env var."}
    url = "https://api.tavily.com/search"
    payload = {"api_key": api_key, "query": query, "max_results": max_results}
    try:
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code != 200:
            return {"error": f"HTTP {r.status_code} - {r.text}"}
        return r.json()
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

SAFE_GLOBALS = {"abs": abs, "round": round, "min": min, "max": max, "sum": sum, "len": len, "math": math}

def python_eval_impl(code: str) -> Dict[str, Any]:
    """
    Evaluate simple mathy expressions safely.
    Blocks imports, file access, and dunder tricks.
    Example inputs: "sum([1,2,3])", "math.sqrt(16)"
    """
    if "__" in code or "import" in code or "open(" in code or "os." in code:
        return {"error": "Not allowed"}
    try:
        val = eval(code, {"__builtins__": {}}, SAFE_GLOBALS)
        return {"result": val}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

# ----------------------------------------------------------
# REGISTER functions as MCP tools (names shown to clients)
# ----------------------------------------------------------
mcp.tool(name="csv_preview", description="Preview first N rows of a CSV.")(csv_preview_impl)
mcp.tool(name="csv_agg", description="Grouped aggregation over a CSV.")(csv_agg_impl)
mcp.tool(name="db_query", description="Run a read-only SQL query on SQLite.")(db_query_impl)
mcp.tool(name="duckduckgo_search", description="Quick web search with DuckDuckGo HTML.")(duckduckgo_search_impl)
mcp.tool(name="tavily_search", description="News/web search via Tavily.")(tavily_search_impl)
mcp.tool(name="python_eval", description="Evaluate small math expressions safely.")(python_eval_impl)

# ----------------------------------------------------------
# REST FACADE (FastAPI) on port 3001
# ----------------------------------------------------------
def start_rest_facade():
    from fastapi import FastAPI, Body
    import uvicorn

    app = FastAPI(title="MCP MultiTool REST Facade")

    @app.post("/tools/csv_preview")
    def http_csv_preview(payload: Dict[str, Any] = Body(...)):
        return csv_preview_impl(**payload)

    @app.post("/tools/csv_agg")
    def http_csv_agg(payload: Dict[str, Any] = Body(...)):
        return csv_agg_impl(**payload)

    @app.post("/tools/db_query")
    def http_db_query(payload: Dict[str, Any] = Body(...)):
        return db_query_impl(**payload)

    @app.post("/tools/duckduckgo_search")
    def http_ddg(payload: Dict[str, Any] = Body(...)):
        return duckduckgo_search_impl(**payload)

    @app.post("/tools/tavily_search")
    def http_tavily(payload: Dict[str, Any] = Body(...)):
        return tavily_search_impl(**payload)

    @app.post("/tools/python_eval")
    def http_python_eval(payload: Dict[str, Any] = Body(...)):
        return python_eval_impl(**payload)

    # Blocks the thread while serving; we'll run it in a daemon thread instead.
    uvicorn.run(app, host="127.0.0.1", port=3001, log_level="info")

# ----------------------------------------------------------
# Entry point: run REST façade (background) + MCP server
# ----------------------------------------------------------

if __name__ == "__main__":
    # Start REST facade in background
    import threading
    t = threading.Thread(target=start_rest_facade, daemon=True)
    t.start()

    # Start MCP server (new API wants stateless_http here)
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=3000,
        stateless_http=True,
    )