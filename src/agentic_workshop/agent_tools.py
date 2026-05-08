from __future__ import annotations

import json
from typing import Any, Callable

from langchain.tools import tool as lc_tool

from .config import Settings
from .database import recent_agent_runs, recent_events
from .tools.gmail import send_email
from .tools.rag import search_corpus
from .tools.sheets import append_dict_row


def _tool_result(value: Any) -> str:
    print(value)
    if isinstance(value, str):
        return value

    def _normalize(item: Any) -> Any:
        if isinstance(item, dict):
            return {str(key): _normalize(val) for key, val in item.items()}
        if isinstance(item, list):
            return [_normalize(val) for val in item]
        if isinstance(item, tuple):
            return [_normalize(val) for val in item]
        if isinstance(item, set):
            return [_normalize(val) for val in item]
        if hasattr(item, "item") and callable(getattr(item, "item")):
            try:
                return item.item()
            except Exception:
                pass
        if hasattr(item, "__dict__") and not isinstance(item, type):
            return _normalize(vars(item))
        return item

    return json.dumps(_normalize(value), ensure_ascii=False, indent=2, default=str)[:4000]


def _extract_answer(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        if "text" in content:
            return _extract_answer(content["text"])
        return json.dumps(content, ensure_ascii=False)
    if isinstance(content, list):
        return " ".join(_extract_answer(c) for c in content)
    return str(content)


def get_tools(settings: Settings) -> list[Callable[..., Any]]:
    """Return all agent tools in one place."""

    @lc_tool
    def search_tool(query: str) -> str:
        """
        Search local RAG corpus for relevant passages. 
        REMEMBER, THIS IS ONLY FOR SEARCHING POLICIES, RULES, INFO ABOUT a company called Fresh Prints. 
        Do not support for searching anything else other than these. Please don't hallucinate, if you don't know something, 
        or you are not soo confident on the result, just do tell that you are not confident or you dont know directly instead of 
        faking or hallucinating. NO HALLUCINATION AT ALL.
        """
        print(f"[Tool] search_tool called with: {query}")
        result = _tool_result(search_corpus(query, settings.rag_db_path, 3))
        print(f"[Tool] search_tool result: {result[:200]}...")
        return result

    @lc_tool
    def send_email_tool(to_address: str, subject: str, body: str) -> str:
        """Send an email using the configured Gmail account."""
        print(f"[Tool] send_email_tool called: to={to_address}, subject={subject}")
        result = _tool_result(send_email(settings.gmail_address, settings.gmail_app_password, to_address, subject, body))
        print(f"[Tool] send_email_tool result: {result}")
        return result

    @lc_tool
    def sheet_append_tool(sheet_name: str, row_json: str) -> str:
        """Append a row to Excel."""
        print(f"[Tool] sheet_append_tool called: sheet={sheet_name}")
        result = _tool_result(append_dict_row(settings.workbook_path, sheet_name, json.loads(row_json)))
        print(f"[Tool] sheet_append_tool result: {result}")
        return result

    @lc_tool
    def db_recent_agent_runs_tool(limit: int = 5) -> str:
        """Read the most recent agent runs from the SQLite database."""
        print(f"[Tool] db_recent_agent_runs_tool called: limit={limit}")
        result = _tool_result(recent_agent_runs(settings.database_path, limit=limit))
        print(f"[Tool] db_recent_agent_runs_tool result: {result}")
        return result

    @lc_tool
    def db_recent_events_tool(limit: int = 10) -> str:
        """Read the most recent event records from the SQLite database."""
        print(f"[Tool] db_recent_events_tool called: limit={limit}")
        result = _tool_result(recent_events(settings.database_path, limit=limit))
        print(f"[Tool] db_recent_events_tool result: {result}")
        return result

    return [
        search_tool,
        send_email_tool,
        sheet_append_tool,
        db_recent_agent_runs_tool,
        db_recent_events_tool,
    ]