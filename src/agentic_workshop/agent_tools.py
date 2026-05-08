from __future__ import annotations

import json
from typing import Any, Callable

from langchain.tools import tool as lc_tool

from .config import Settings
from .tools.gmail import send_email
from .tools.rag import search_corpus
from .tools.sheets import append_dict_row


def _tool_result(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=2)[:4000]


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


def get_tools(settings: Settings, sub_agent: Any) -> list[Callable[..., Any]]:
    """Return all agent tools in one place."""

    @lc_tool
    def search_tool(query: str) -> str:
        """Search local RAG corpus for relevant passages."""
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
    def research_tool(query: str) -> str:
        """Useful for when you need to research a topic."""
        print(f"[Tool] research_tool called with: {query}")
        result = sub_agent.invoke({"messages": [("user", query)]})
        if isinstance(result, dict):
            msgs = result.get("messages", [])
            if msgs:
                content = getattr(msgs[-1], "content", None)
                if content is not None:
                    answer = _extract_answer(content)
                    print(f"[Tool] research_tool result: {answer[:200]}...")
                    return answer
        res = str(result)
        print(f"[Tool] research_tool result: {res[:200]}...")
        return res

    return [research_tool, search_tool, send_email_tool, sheet_append_tool]