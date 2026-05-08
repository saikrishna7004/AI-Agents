from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI


class GeminiError(RuntimeError):
    pass


def _model(api_key: str, model: str, temperature: float) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=api_key,
        temperature=temperature,
    )


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            else:
                parts.append(str(item))
        return "".join(parts).strip()
    return str(content).strip()


def generate_text(
    api_key: str,
    model: str,
    prompt: str,
    *,
    system_instruction: str | None = None,
    temperature: float = 0.2,
) -> str:
    """Generate plain text from Gemini through LangChain."""

    messages = [HumanMessage(content=prompt)]
    if system_instruction:
        messages.insert(0, SystemMessage(content=system_instruction))
    response = _model(api_key, model, temperature).invoke(messages)
    return _extract_text(getattr(response, "content", response))
