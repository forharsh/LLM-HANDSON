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
import warnings
from typing import Dict, Any
from fastmcp import FastMCP

from capstone.servers.tools.account import account_lookup_impl
from capstone.servers.tools.invoice import invoice_status_impl
from capstone.servers.tools.retrieve_docs import retrieve_docs_impl
from capstone.servers.tools.ticket import ticket_summary_impl
from capstone.servers.tools.usage import usage_report_impl

# ----------------------------------------------------------
# MCP Server Setup
# ----------------------------------------------------------

# Create the FastMCP instance (server).
# No stateless_http here — meaning it maintains internal state if needed.
mcp = FastMCP(name="RetrieverServer")  # (no stateless_http here)

# Register this Python function as an MCP tool
# so LLM clients can call it as `retrieve_docs`.
mcp.tool(name="retrieve_docs", description="Retrieve top-k docs from FAISS.")(retrieve_docs_impl)
mcp.tool(name="account_lookup", description="Lookup account details")(account_lookup_impl)
mcp.tool(name="invoice_status", description="Get invoice details")(invoice_status_impl)
mcp.tool(name="ticket_summary", description="Summarize open tickets")(ticket_summary_impl)
mcp.tool(name="usage_report", description="Report usage vs limits")(usage_report_impl)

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

    @app.post("/tools/account_lookup")
    def account_lookup(payload: Dict[str, Any] = Body(...)):
        return account_lookup_impl(**payload)

    @app.post("/tools/invoice_status")
    def invoice_status(payload: Dict[str, Any] = Body(...)):
        return invoice_status_impl(**payload)

    @app.post("/tools/ticket_summary")
    def ticket_summary(payload: Dict[str, Any] = Body(...)):
        return ticket_summary_impl(**payload)

    @app.post("/tools/usage_report")
    def usage_report(payload: Dict[str, Any] = Body(...)):
        return usage_report_impl(**payload)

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
        port=3002,
        stateless_http=True,
    )