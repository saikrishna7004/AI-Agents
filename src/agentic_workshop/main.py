from __future__ import annotations

import argparse
import json
import sys

from .agent import run_agent
from .config import get_settings
from .database import init_db
from .telegram_bot import run_bot
from .tools.rag import ingest_corpus, search_corpus
from dotenv import load_dotenv

load_dotenv()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agentic-bot", description="Agentic workshop demo")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("bot", help="Start the Telegram bot")

    ask_parser = subparsers.add_parser("ask", help="Ask the general agent")
    ask_parser.add_argument("query", nargs="+", help="Question for the agent")

    search_parser = subparsers.add_parser("search", help="Ask the RAG to search")
    search_parser.add_argument("query", nargs="+", help="Question for the agent")

    subparsers.add_parser("ingest", help="Index the local RAG corpus")
    return parser

def main() -> None:
    settings = get_settings()
    parser = _build_parser()
    args = parser.parse_args()

    init_db(settings.database_path)
    if args.command == "bot":
        run_bot(settings)
        return
    if args.command == "ask":
        query = " ".join(args.query)
        result = run_agent(settings, query)
        print(result.answer)
        return
    if args.command == "search":
        query = " ".join(args.query)
        result = search_corpus(query, settings.rag_db_path, 3)
        print(result)
        return
    if args.command == "ingest":
        result = ingest_corpus(settings.rag_corpus_dir, settings.rag_db_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    parser.print_help(sys.stderr)


if __name__ == "__main__":
    main()
