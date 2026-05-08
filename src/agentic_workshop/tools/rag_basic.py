from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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


def _connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_rag_store(database_path: Path) -> None:
    """Create the local FTS index used for retrieval."""

    with _connect(database_path) as connection:
        connection.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS documents
            USING fts5(title, content, source UNINDEXED, updated_at UNINDEXED)
            """
        )


def ingest_corpus(corpus_dir: Path, database_path: Path) -> dict[str, Any]:
    """Index markdown, text, and PDF files from a local corpus directory."""

    corpus_dir.mkdir(parents=True, exist_ok=True)
    init_rag_store(database_path)
    indexed = 0
    with _connect(database_path) as connection:
        for file_path in corpus_dir.rglob("*"):
            if not file_path.is_file() or file_path.suffix.lower() not in {".md", ".txt", ".pdf"}:
                continue
            content = _extract_text_from_file(file_path)
            if not content:
                continue
            title = file_path.stem.replace("_", " ").title()
            connection.execute("DELETE FROM documents WHERE source = ?", (str(file_path),))
            connection.execute(
                "INSERT INTO documents (title, content, source, updated_at) VALUES (?, ?, ?, ?)",
                (title, content, str(file_path), datetime.now(timezone.utc).isoformat()),
            )
            indexed += 1
    return {"status": "indexed", "count": indexed, "corpus_dir": str(corpus_dir)}


def search_corpus(query: str, database_path: Path, limit: int = 3) -> list[dict[str, Any]]:
    """Search the local corpus and return the most relevant snippets."""

    init_rag_store(database_path)
    with _connect(database_path) as connection:
        try:
            rows = connection.execute(
                """
                SELECT title, source, snippet(documents, 1, '[', ']', '...', 12) AS excerpt
                FROM documents
                WHERE documents MATCH ?
                ORDER BY bm25(documents)
                LIMIT ?
                """,
                (query, limit),
            ).fetchall()
        except sqlite3.OperationalError:
            rows = connection.execute(
                """
                SELECT title, source, substr(content, 1, 300) AS excerpt
                FROM documents
                WHERE lower(content) LIKE lower(?)
                LIMIT ?
                """,
                (f"%{query}%", limit),
            ).fetchall()
    return [dict(row) for row in rows]
