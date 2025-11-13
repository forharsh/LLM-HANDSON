# servers/retriever/tools/retrieve_docs.py
# ==========================================================
# Purpose:
#   Implements the MCP retrieval tool logic separately from
#   the server (for clean modularity and reusability).
# ==========================================================

from typing import Dict, Any
from pathlib import Path
import os, warnings

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

from capstone.constants.constants import EMBED_MODEL

warnings.filterwarnings("ignore", category=DeprecationWarning)
load_dotenv()

root_dir = Path(__file__).resolve().parents[2]  # project root
FAISS_DIR = root_dir / "index"

# --- Embeddings model setup ---
emb = OpenAIEmbeddings(model=EMBED_MODEL)

# --- Load or bootstrap FAISS index ---
def load_or_bootstrap_faiss() -> FAISS:
    try:
        print("Loading FAISS from:", FAISS_DIR)
        return FAISS.load_local(str(FAISS_DIR), emb, allow_dangerous_deserialization=True)
    except Exception as e:
        print(f"[warn] Could not load FAISS index at {FAISS_DIR}: {e}")
        print("[info] Bootstrapping in-memory demo index...")
        seed_docs = [
            Document(page_content="MCP enables models to call external capabilities.", metadata={"source":"kb:mcp"}),
            Document(page_content="A2A refers to agent-to-agent collaboration.", metadata={"source":"kb:a2a"}),
        ]
        return FAISS.from_documents(seed_docs, emb)

# --- Initialize DB once ---
db = load_or_bootstrap_faiss()

# --- Tool implementation ---
def retrieve_docs_impl(query: str, k: int = 2) -> Dict[str, Any]:
    """
    Semantic retrieval over FAISS vector store.
    """
    try:
        docs = db.similarity_search(query, k=k)
        return {"results": [{"content": d.page_content, "metadata": d.metadata} for d in docs]}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
