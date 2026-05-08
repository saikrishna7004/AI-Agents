# Agentic Workshop Demo

A small, free-tier-friendly agentic AI app for a one-day workshop.

## What it demonstrates

- A Gemini-backed agent loop that can call tools.
- LangChain and LangGraph for Gemini-backed agent orchestration.
- Telegram chat as the user interface.
- Gmail integration through IMAP and SMTP.
- Excel sheet reads and writes through `openpyxl`.
- Weather lookup through the free Open-Meteo API.
- Advanced local RAG using LlamaIndex with Qwen embeddings (with SQLite FTS fallback).
- A second LLM call for peer review or model-to-model conversation.
- SQLite storage for workflow logs and audit trails.

## Setup

1. Create and activate a Python environment.
2. Install the package in editable mode:

   ```bash
   python -m pip install -e .
   ```

3. Copy `.env.example` to `.env` and fill in the values you want to use.
4. Add documents to `data/corpus/` for the RAG demo. Supported formats: `.txt`, `.md`, `.pdf`.

## RAG Configuration

The system uses an intelligent RAG stack that defaults to **LlamaIndex with Qwen embeddings** for sophisticated local semantic search, with an automatic fallback to **SQLite FTS** if dependencies are unavailable. Both support **text, markdown, and PDF documents**.

### Advanced RAG (LlamaIndex + Qwen)

Uses the [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) model for embeddings. All processing is local; no external APIs needed. PDF extraction via PyMuPDF (fitz).

```bash
python -m pip install llama-index-core llama-index-embeddings-huggingface sentence-transformers pymupdf
```

### Basic RAG Fallback

If advanced RAG dependencies are not available, the system automatically falls back to SQLite FTS (Full Text Search), which still provides good results for keyword-based retrieval.

## Run

Start the Telegram bot:

```bash
agentic-bot bot
```

Or run a workflow from the terminal:

```bash
agentic-bot workflow gmail
agentic-bot workflow research "What is agentic AI?"
agentic-bot workflow ops "Bengaluru"
```

You can also ask the agent directly:

```bash
agentic-bot ask "Summarize the latest unread email and draft a reply"
```

## Telegram commands

- `/start` for help
- `/ask <question>` for the general agent
- `/workflow gmail` for Gmail triage
- `/workflow research <question>` for RAG plus peer review
- `/workflow ops <city>` for weather plus digest generation

## Required environment variables

- `GEMINI_API_KEY`
- `TELEGRAM_BOT_TOKEN`

## Optional environment variables

- `PRIMARY_MODEL`
- `PEER_MODEL`
- `GMAIL_ADDRESS`
- `GMAIL_APP_PASSWORD`
- `WORKBOOK_PATH`
- `DATABASE_PATH`
- `RAG_DB_PATH`
- `RAG_CORPUS_DIR`
