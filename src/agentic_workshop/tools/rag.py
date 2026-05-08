from __future__ import annotations

from pathlib import Path
from typing import Any

from .rag_basic import ingest_corpus as ingest_corpus_basic
from .rag_basic import search_corpus as search_corpus_basic


class RagError(RuntimeError):
    pass


_use_advanced = True


def ingest_corpus(corpus_dir: Path, database_path: Path | None = None) -> dict[str, Any]:
    """Index documents using LlamaIndex (advanced) or SQLite FTS (basic) fallback."""

    global _use_advanced

    if _use_advanced:
        try:
            from .rag_advanced_custom import ingest_corpus as ingest_corpus_advanced

            return ingest_corpus_advanced(corpus_dir, database_path)
        except Exception as error:
            _use_advanced = False
            return {
                "status": "fallback",
                "method": "basic",
                "warning": f"Advanced RAG unavailable, using basic. Error: {str(error)[:100]}",
                "result": ingest_corpus_basic(corpus_dir, database_path),
            }

    return ingest_corpus_basic(corpus_dir, database_path)


def search_corpus(query: str, database_path: Path | None = None, limit: int = 3) -> list[dict[str, Any]]:
    """Search documents using LlamaIndex (advanced) or SQLite FTS (basic) fallback."""

    global _use_advanced

    if _use_advanced:
        try:
            from .rag_advanced_custom import search_corpus as search_corpus_advanced

            return search_corpus_advanced(query, database_path, limit)
        except Exception as error:
            _use_advanced = False
            print('Advanced failed: ', error)
            return search_corpus_basic(query, database_path, limit)

    return search_corpus_basic(query, database_path, limit)
