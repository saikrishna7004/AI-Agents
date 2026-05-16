from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP


from .database import recent_agent_runs, recent_events
from .tools.rag import ingest_corpus, search_corpus


mcp = FastMCP("agentic-workshop-rag")
DEFAULT_CORPUS_DIR = Path("data/corpus").resolve()
DEFAULT_DATABASE_PATH = Path("data/rag.db").resolve()


def _normalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, tuple):
        return [_normalize(item) for item in value]
    if isinstance(value, set):
        return [_normalize(item) for item in value]
    if hasattr(value, "item") and callable(getattr(value, "item")):
        try:
            return value.item()
        except Exception:
            pass
    return value


@mcp.tool()
def rag_ingest() -> dict[str, Any]:
    """Index the configured local corpus into the FAISS-backed RAG store."""

    result = ingest_corpus(DEFAULT_CORPUS_DIR, DEFAULT_DATABASE_PATH)
    return _normalize(result)


@mcp.tool()
def rag_search(query: str, limit: int = 3) -> list[dict[str, Any]]:
    """Search the indexed corpus for relevant Fresh Prints related policies."""

    result = search_corpus(query, DEFAULT_DATABASE_PATH, limit=limit)
    return _normalize(result)


@mcp.tool()
def rag_summarize(query: str, limit: int = 3) -> str:
    """Search the indexed corpus and return a compact plain-text summary, for Fresh Prints related policies."""

    snippets = rag_search(query=query, limit=limit)
    if not snippets:
        return "No relevant documents found."

    texts = []
    for snippet in snippets:
        metadata = snippet.get("metadata", {}) if isinstance(snippet, dict) else {}
        text = metadata.get("text", "") if isinstance(metadata, dict) else ""
        if text:
            texts.append(text)

    if not texts:
        return "No relevant documents found."

    summary = "\n\n".join(texts)
    return json.dumps({"query": query, "summary": summary}, ensure_ascii=False, indent=2)


@mcp.tool()
def db_recent_agent_runs(limit: int = 5) -> list[dict[str, Any]]:
    """Read the most recent agent runs from SQLite."""

    return _normalize(recent_agent_runs(DEFAULT_DATABASE_PATH, limit=limit))

@mcp.tool()
def db_recent_events(limit: int = 10) -> list[dict[str, Any]]:
    """Read the most recent events from SQLite."""

    return _normalize(recent_events(DEFAULT_DATABASE_PATH, limit=limit))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()