from __future__ import annotations

import json
from typing import Any

from .config import Settings
from .database import log_event, log_workflow_run
from .llm import generate_text
from .tools.gmail import list_unread_emails
from .tools.rag import ingest_corpus, search_corpus
from .tools.sheets import append_dict_row
from .tools.weather import get_weather


def workflow_gmail_triage(settings: Settings, limit: int = 5) -> dict[str, Any]:
    """Read unread Gmail messages, write them to Excel, and summarize them."""

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    messages = list_unread_emails(settings.gmail_address, settings.gmail_app_password, limit=limit)
    if not messages:
        summary = {"workflow": "gmail", "summary": "No unread Gmail messages were found.", "items": []}
        log_workflow_run(settings.database_path, "gmail", str(limit), json.dumps(summary, ensure_ascii=False))
        return summary

    items: list[dict[str, Any]] = []
    for message in messages:
        review_prompt = f"""
Classify this email for a faculty workshop assistant.
Return one short paragraph with priority, suggested next step, and whether a reply is needed.

From: {message['from']}
Subject: {message['subject']}
Preview: {message['preview']}
""".strip()
        review = generate_text(settings.gemini_api_key, settings.peer_model, review_prompt)
        row = {
            "from": message["from"],
            "subject": message["subject"],
            "date": message["date"],
            "preview": message["preview"],
            "review": review,
        }
        append_dict_row(settings.workbook_path, "Gmail Triage", row)
        log_event(settings.database_path, "gmail", f"Triaged email {message['id']} with subject {message['subject']}")
        items.append({"email": message, "review": review})

    summary = {"workflow": "gmail", "count": len(items), "items": items}
    log_workflow_run(settings.database_path, "gmail", str(limit), json.dumps(summary, ensure_ascii=False))
    return summary


def workflow_research_assistant(settings: Settings, question: str) -> dict[str, Any]:
    """Run local RAG over workshop documents and ask a second model to review the answer."""

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    ingest_corpus(settings.rag_corpus_dir, settings.rag_db_path)
    snippets = search_corpus(question, settings.rag_db_path, limit=4)
    context = "\n\n".join(f"Title: {item['title']}\nSnippet: {item['excerpt']}" for item in snippets) or "No local context found."

    answer_prompt = f"""
Answer the user's question using only the supplied context when possible.
If the context is not enough, say what is missing.

Question: {question}

Context:
{context}
""".strip()
    answer = generate_text(settings.gemini_api_key, settings.primary_model, answer_prompt)

    review_prompt = f"""
Review the answer below for factual clarity and coverage. Return a short critique only.

Question: {question}
Answer: {answer}
Context: {context}
""".strip()
    review = generate_text(settings.gemini_api_key, settings.peer_model, review_prompt)

    result = {"workflow": "research", "question": question, "snippets": snippets, "answer": answer, "review": review}
    log_workflow_run(settings.database_path, "research", question, json.dumps(result, ensure_ascii=False))
    return result


def workflow_ops_digest(settings: Settings, city: str) -> dict[str, Any]:
    """Summarize the weather for a location and create a short digest."""

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    weather = get_weather(city)
    digest_prompt = f"""
Turn this weather data into a short operational digest for a workshop audience.
Mention any practical impact in one or two lines.

Weather data:
{json.dumps(weather, ensure_ascii=False, indent=2)}
""".strip()
    digest = generate_text(settings.gemini_api_key, settings.primary_model, digest_prompt)

    result = {"workflow": "ops", "weather": weather, "digest": digest}
    log_workflow_run(settings.database_path, "ops", city, json.dumps(result, ensure_ascii=False))
    log_event(settings.database_path, "weather", f"Created weather digest for {city}")
    return result
