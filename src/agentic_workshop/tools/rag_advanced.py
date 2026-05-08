from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core import load_index_from_storage
from llama_index.core.storage.storage_context import StorageContext
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

try:
    from llama_index.llms.google_genai import GoogleGenAI
except ImportError:
    GoogleGenAI = None

try:
    import fitz
except ImportError:
    fitz = None


class RagError(RuntimeError):
    pass


def _extract_text_from_file(file_path: Path) -> str:
    """Extract text from markdown, text, or PDF files."""

    suffix = file_path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return file_path.read_text(encoding="utf-8", errors="ignore")
    elif suffix == ".pdf" and fitz:
        try:
            document = fitz.open(file_path)
            text = ""
            for page in document:
                text += page.get_text()
            document.close()
            return text
        except Exception:
            return ""
    return ""

_index = None
_corpus_path = None


def _persist_dir_for(corpus_dir: Path, database_path: Path | None) -> Path:
    """Return a directory path that is safe for LlamaIndex persistence."""

    if database_path is None:
        return corpus_dir / ".index"

    database_path = Path(database_path)
    if database_path.suffix:
        return database_path.with_suffix(".index")
    return database_path



def ingest_corpus(corpus_dir: Path, database_path: Path | None = None) -> dict[str, Any]:
    """Index markdown, text, and PDF files using LlamaIndex with Qwen embeddings."""

    global _index, _corpus_path
    try:
        corpus_dir.mkdir(parents=True, exist_ok=True)
        documents = []
        indexed = 0

        for file_path in corpus_dir.rglob("*"):
            if not file_path.is_file() or file_path.suffix.lower() not in {".md", ".txt", ".pdf"}:
                continue
            content = _extract_text_from_file(file_path)
            if not content:
                continue
            title = file_path.stem.replace("_", " ").title()
            documents.append(Document(text=content, metadata={"title": title, "source": str(file_path)}))
            indexed += 1

        if indexed == 0:
            return {"status": "indexed", "count": 0, "corpus_dir": str(corpus_dir), "note": "no documents found"}

        Settings.embed_model = HuggingFaceEmbedding(model_name="Qwen/Qwen3-Embedding-0.6B")

        persist_dir = _persist_dir_for(corpus_dir, database_path)
        persist_dir.mkdir(parents=True, exist_ok=True)

        storage_context = StorageContext.from_defaults()
        _index = VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            show_progress=False,
        )

        try:
            _index.storage_context.persist(persist_dir=str(persist_dir))
        except Exception:
            pass

        _corpus_path = corpus_dir

        return {
            "status": "indexed",
            "count": indexed,
            "corpus_dir": str(corpus_dir),
            "embedding": "Qwen3-Embedding-0.6B",
            "persist_dir": str(persist_dir),
        }
    except Exception as error:
        raise RagError(f"Failed to ingest corpus: {error}")


def search_corpus(query: str, database_path: Path | None = None, limit: int = 3) -> list[dict[str, Any]]:
    """Search the local corpus using vector similarity with optional reranking."""

    try:
        global _index

        if _index is None:
            if database_path is None:
                raise RagError("Corpus not indexed. Call ingest_corpus first or provide database_path to load persisted index.")
        
            Settings.embed_model = HuggingFaceEmbedding(
                model_name="Qwen/Qwen3-Embedding-0.6B"
            )

            persist_dir = _persist_dir_for(Path("."), database_path)
            if not persist_dir.exists():
                raise RagError("Persisted index not found. Call ingest_corpus first.")

            storage_context = StorageContext.from_defaults(persist_dir=str(persist_dir))
            _index = load_index_from_storage(storage_context)

        retriever = _index.as_retriever(similarity_top_k=max(limit * 4, 10))
        nodes = retriever.retrieve(query)

        results = []
        for node in nodes[:limit]:
            metadata = getattr(node.node, "metadata", {}) or {}
            results.append(
                {
                    "title": metadata.get("title", "Unknown"),
                    "source": metadata.get("source", "Unknown"),
                    "excerpt": node.node.get_content(),
                    "score": node.score or 0.0,
                }
            )
        print('[RAG Output]', results)

        return results
    except Exception as error:
        raise RagError(f"Search failed: {error}")
