# serverRetriever.py
# ==========================================================
# Purpose:
#   This script runs an MCP-compatible retriever server that
#   exposes a FAISS vector store to LLMs (via MCP), and also
#   provides a REST API façade for external HTTP access.
#
#   It demonstrates:
#     - Using FAISS for semantic document retrieval
#     - Exposing LangChain retrievers as MCP tools
#     - Running both MCP and REST interfaces together
# ==========================================================
from fastmcp import FastMCP
from typing import Dict, Any
from pathlib import Path
import os, warnings

from dotenv import load_dotenv
load_dotenv()
warnings.filterwarnings("ignore", category=DeprecationWarning)


# ----------------------------------------------------------
# Vector store (FAISS) setup
# ----------------------------------------------------------

# Import FAISS for vector indexing, OpenAIEmbeddings for encoding text,
# and Document class to wrap text content with metadata.
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

BASE_DIR = Path(__file__).resolve().parent # directory where this script is located
INDEX_DIR = BASE_DIR / "faiss_index"  # FAISS index folder (prebuilt or will be created)


# Initialize embeddings model (requires OPENAI_API_KEY in .env)
# If EMBED_MODEL not set in environment, default to text-embedding-3-small
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
emb = OpenAIEmbeddings(model=EMBED_MODEL)

def load_or_bootstrap_faiss() -> FAISS:
    """
    Load an existing FAISS vector index if available.
    If not found, automatically create (bootstrap) a small in-memory demo index.
    """
    try:
        # Allow deserialization for local demo index
        return FAISS.load_local(str(INDEX_DIR), emb, allow_dangerous_deserialization=True)
    except Exception as e:
        # Fallback (so server still runs even if index missing)
        print(f"[warn] Could not load FAISS index at {INDEX_DIR}: {e}")
        print("[info] Bootstrapping in-memory demo index with 4 docs...")
        seed_docs = [
            Document(page_content="MCP is a protocol for tool-capable models to call external capabilities.", metadata={"source":"kb:mcp"}),
            Document(page_content="ACP refers to agent communication patterns such as routing or hand-offs.", metadata={"source":"kb:acp"}),
            Document(page_content="A2A stands for agent-to-agent messaging and collaboration.", metadata={"source":"kb:a2a"}),
            Document(page_content="ANP is used informally to describe agent networking protocols in multi-agent systems.", metadata={"source":"kb:anp"}),
        ]
        return FAISS.from_documents(seed_docs, emb)

db = load_or_bootstrap_faiss()

# ----------------------------------------------------------
# MCP Server Setup
# ----------------------------------------------------------

# Create the FastMCP instance (server). 
# No stateless_http here — meaning it maintains internal state if needed.
mcp = FastMCP(name="RetrieverServer")  # (no stateless_http here)

def retrieve_docs_impl(query: str, k: int = 3) -> Dict[str, Any]:
    """
    Actual function that performs semantic similarity search
    over the FAISS vector index.
    
    Parameters:
        query: the text query to search for
        k: number of top results to return
    Returns:
        A JSON dictionary with "results" or "error"
    """

    try:
        docs = db.similarity_search(query, k=k)
        return {"results": [{"content": d.page_content, "metadata": d.metadata} for d in docs]}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

# Register this Python function as an MCP tool
# so LLM clients can call it as `retrieve_docs`.
mcp.tool(name="retrieve_docs", description="Retrieve top-k docs from FAISS.")(retrieve_docs_impl)

# --- REST façade (FastAPI) on :3001 ---
def start_rest_facade():
    """
    Starts a lightweight REST API façade (FastAPI + Uvicorn)
    to make the retriever callable via normal HTTP POST requests.
    Useful for testing or integration with other apps.
    """
    from fastapi import FastAPI, Body
    import uvicorn

    app = FastAPI(title="MCP Retriever REST Facade")

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.post("/tools/retrieve_docs")
    def http_retrieve_docs(payload: Dict[str, Any] = Body(...)):
        return retrieve_docs_impl(**payload)

    uvicorn.run(app, host="127.0.0.1", port=3001, log_level="info")

# ----------------------------------------------------------
# Entry Point
# ----------------------------------------------------------

if __name__ == "__main__":
    """
    When this script is executed directly:
    - Start the REST façade (in background thread)
    - Then start the MCP server (on port 3000)
    """
    import threading
    t = threading.Thread(target=start_rest_facade, daemon=True)
    t.start()

    # Launch the MCP retriever server (on port 3000)
    # 'stateless_http=True' ensures each request is independent.
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=3000,
        stateless_http=True,
    )
