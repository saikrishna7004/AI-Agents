from __future__ import annotations

import asyncio
import json

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

from .agent import run_agent
from .config import Settings


def _chunk_text(text: str, size: int = 3800) -> list[str]:
    return [text[index : index + size] for index in range(0, len(text), size)] or [""]


async def _reply(update: Update, text: str) -> None:
    message = update.effective_message
    if message is None:
        return
    for chunk in _chunk_text(text):
        await message.reply_text(chunk)


def build_application(settings: Settings) -> Application:
    """Create the Telegram application with all command handlers attached."""

    application = ApplicationBuilder().token(settings.telegram_bot_token).build()

    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await _reply(
            update,
            "Agentic workshop bot ready. Send a message or use /ask — the agent will decide which tool to use.",
        )

    async def ask(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = " ".join(context.args).strip()
        if not query and update.message and update.message.text:
            query = update.message.text.partition(" ")[2].strip()
        if not query:
            await _reply(update, "Use /ask followed by a question.")
            return
        if update.effective_chat:
            await update.effective_chat.send_action(ChatAction.TYPING)
        result = await asyncio.to_thread(run_agent, settings, query)
        await _reply(update, result.answer)
        if result.trace:
            trace_text = json.dumps(result.trace[:5], ensure_ascii=False, indent=2)
            await _reply(update, f"Trace:\n{trace_text}")

    async def relay_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not update.message or not update.message.text:
            return
        if update.message.text.startswith("/") and len(update.message.text.split()) == 1:
            return
        if update.effective_chat:
            await update.effective_chat.send_action(ChatAction.TYPING)
        result = await asyncio.to_thread(run_agent, settings, update.message.text)
        await _reply(update, result.answer)
        if result.trace:
            trace_text = json.dumps(result.trace[:5], ensure_ascii=False, indent=2)
            await _reply(update, f"Trace:\n{trace_text}")

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("ask", ask))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, relay_text))
    return application


def run_bot(settings: Settings) -> None:
    """Start the Telegram bot in polling mode."""

    print('Bot Listening')
    application = build_application(settings)
    application.run_polling(allowed_updates=Update.ALL_TYPES)
