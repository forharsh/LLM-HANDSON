from pathlib import Path

MCP_BASE = "http://127.0.0.1:3001"
MODEL = "gpt-4o-mini"
EMBED_MODEL = "text-embedding-3-small"
root_dir = Path(__file__).resolve().parents[1]
KB_DIR = root_dir / "data" / "kb"
FAISS_DIR = root_dir / "index"
ROUTER_PROMPT_DIR = root_dir / "prompts" / "router.md"
SYNTHESIZE_PROMPT_DIR = root_dir / "prompts" / "synthesize.md"
SYNTHESIZE_RAG_DIR = root_dir / "prompts" / "synthesize_rag.md"
ESCALATE_PROMPT_DIR = root_dir / "prompts" / "escalate.md"