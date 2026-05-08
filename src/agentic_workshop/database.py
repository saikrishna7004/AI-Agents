from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(database_path: Path) -> None:
    """Create the SQLite tables used by the workshop demo."""

    with _connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                category TEXT NOT NULL,
                detail TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS workflow_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                workflow_name TEXT NOT NULL,
                input_text TEXT NOT NULL,
                output_text TEXT NOT NULL
            )
            """
        )


def log_event(database_path: Path, category: str, detail: str) -> None:
    """Store a short event record for later inspection."""

    init_db(database_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect(database_path) as connection:
        connection.execute(
            "INSERT INTO events (created_at, category, detail) VALUES (?, ?, ?)",
            (created_at, category, detail),
        )


def log_workflow_run(database_path: Path, workflow_name: str, input_text: str, output_text: str) -> None:
    """Store a workflow invocation and its final output."""

    init_db(database_path)
    created_at = datetime.now(timezone.utc).isoformat()
    print(output_text)
    if isinstance(output_text, list):
        output_text = " ".join(str(item) for item in output_text)
    else:
        output_text = str(output_text)
    
    with _connect(database_path) as connection:
        connection.execute(
            "INSERT INTO workflow_runs (created_at, workflow_name, input_text, output_text) VALUES (?, ?, ?, ?)",
            (created_at, workflow_name, input_text, output_text),
        )


def recent_events(database_path: Path, limit: int = 10) -> list[dict[str, Any]]:
    """Return the most recent event rows."""

    init_db(database_path)
    with _connect(database_path) as connection:
        rows = connection.execute(
            "SELECT created_at, category, detail FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
