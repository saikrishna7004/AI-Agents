from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import HumanMessage

from .agent_tools import get_tools
from .config import Settings
from .database import log_workflow_run
from .llm import GeminiError, _model

@dataclass(slots=True)
class AgentOutcome:
    answer: str
    trace: list[dict[str, Any]]

def _extract_answer(content: Any) -> str:
    """Safely extract answer text from message content."""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        if "text" in content:
            return _extract_answer(content["text"])
        return json.dumps(content, ensure_ascii=False)
    if isinstance(content, list):
        return " ".join(_extract_answer(c) for c in content)
    return str(content)

def run_agent(settings: Settings, user_prompt: str, max_steps: int = 4) -> AgentOutcome:
    """Use LangChain `create_agent` + `@tool` pattern only."""
    print(f"[Agent] Incoming: {user_prompt[:100]}..." if len(user_prompt) > 100 else f"[Agent] Incoming: {user_prompt}")

    if not settings.gemini_api_key:
        raise GeminiError("GEMINI_API_KEY is missing.")

    try:
        from langchain.agents import create_agent
        from langchain.tools import tool as lc_tool
    except Exception as e:
        raise ImportError("langchain.agents.create_agent is required — install a compatible langchain version") from e

    model_obj = _model(settings.gemini_api_key, settings.primary_model, 0.2)

    sub_agent = create_agent(model=model_obj, tools=get_tools(settings, None)[1:2], prompt="You are a research assistant. Find and summarize information.")

    tools = get_tools(settings, sub_agent)
    main_agent = create_agent(model=model_obj, tools=tools, system_prompt="You are a concise assistant that may call tools.")

    print(f"[Agent] Invoking main agent with tools:", tools)
    resp = main_agent.invoke({"messages": [HumanMessage(content=user_prompt)]})
    print(f"[Agent] Raw response type: {type(resp).__name__}")
    
    if isinstance(resp, dict):
        msgs = resp.get("messages", [])
        if msgs:
            content = getattr(msgs[-1], "content", None)
            answer = _extract_answer(content) if content is not None else str(resp)
        else:
            answer = str(resp)
    else:
        answer = str(resp)

    print(f"[Agent] Reply: {answer[:100]}..." if len(answer) > 100 else f"[Agent] Reply: {answer}")
    answer_str = _extract_answer(answer) if not isinstance(answer, str) else answer
    log_workflow_run(settings.database_path, "agent", user_prompt, answer_str)
    return AgentOutcome(answer=answer_str, trace=[])
