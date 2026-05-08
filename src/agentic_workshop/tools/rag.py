from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import get_settings
from ..rag_helpers.data_loader import load_all_documents
from ..rag_helpers.vectorstore import FaissVectorStore


class RagError(RuntimeError):
    pass


def _persist_dir(database_path: Path | None) -> str:
    if database_path is None:
        return str(Path("faiss_store"))

    database_path = Path(database_path)
    if database_path.suffix:
        return str(database_path.with_suffix(".index"))
    return str(database_path)


def ingest_corpus(corpus_dir: Path, database_path: Path | None = None) -> dict[str, Any]:
    persist_dir = _persist_dir(database_path)
    docs = load_all_documents(str(corpus_dir))
    store = FaissVectorStore(persist_dir)
    store.build_from_documents(docs)
    store.load()
    return {"status": "indexed", "count": len(docs), "corpus_dir": str(corpus_dir), "persist_dir": persist_dir}


def search_corpus(query: str, database_path: Path | None = None, limit: int = 3) -> list[dict[str, Any]]:
    persist_dir = _persist_dir(database_path)
    store = FaissVectorStore(persist_dir)
    faiss_path = Path(persist_dir) / "faiss.index"
    meta_path = Path(persist_dir) / "metadata.pkl"
    if not (faiss_path.exists() and meta_path.exists()):
        settings = get_settings()
        ingest_corpus(settings.rag_corpus_dir, database_path)
    store.load()
    return store.query(query, top_k=limit)
