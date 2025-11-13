import os
from pathlib import Path
from typing import List
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.schema import Document
from langchain.vectorstores import FAISS
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from capstone.constants.constants import KB_DIR, FAISS_DIR

load_dotenv()


def load_kb_documents(kb_dir: Path) -> List[Document]:
    docs = []
    for p in sorted(kb_dir.glob("*.md")):
        loader = TextLoader(p, encoding="utf-8")
        documents = loader.load()
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)  # Small size for demo
        chunks = splitter.split_documents(documents)
        print(f"Chunks: {len(chunks)}")
        for i, c in enumerate(chunks):
            c.metadata["source"] = str(p.name)
            c.metadata["chunk_id"] = i
        docs.extend(chunks)
    return docs

def build_faiss(docs: List[Document], persist_dir: Path):
    persist_dir.mkdir(parents=True, exist_ok=True)
    EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    index = FAISS.from_documents(docs, embeddings)
    index.save_local(str(persist_dir))
    print(f"Saved FAISS index at: {persist_dir.resolve()}")

if __name__ == "__main__":
    docs = load_kb_documents(KB_DIR)
    if not docs:
        raise SystemExit(f"No docs found in {KB_DIR}. Put KB markdown files there.")
    build_faiss(docs, FAISS_DIR)

    # EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
    # embeddings = OpenAIEmbeddings(model=EMBED_MODEL)
    # db = FAISS.load_local(str(FAISS_DIR), embeddings, allow_dangerous_deserialization=True)
    # querys = "pricing plans?"
    # k = 2
    # docs = db.similarity_search(querys, k=k)
    # for d in docs:
    #     print(f"{d.metadata} and {d.page_content} ")
    # {"results": [{"content": d.page_content, "metadata": d.metadata} for d in docs]}

