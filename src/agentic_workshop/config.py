from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    primary_model: str = Field(default="gemini-2.0-flash", alias="PRIMARY_MODEL")
    peer_model: str = Field(default="gemini-2.0-flash-lite", alias="PEER_MODEL")
    gmail_address: str = Field(default="", alias="GMAIL_ADDRESS")
    gmail_app_password: str = Field(default="", alias="GMAIL_APP_PASSWORD")
    workbook_path: Path = Field(default=Path("data/workbook.xlsx"), alias="WORKBOOK_PATH")
    database_path: Path = Field(default=Path("data/app.db"), alias="DATABASE_PATH")
    rag_db_path: Path = Field(default=Path("data/rag.db"), alias="RAG_DB_PATH")
    rag_corpus_dir: Path = Field(default=Path("data/corpus"), alias="RAG_CORPUS_DIR")
    debug: Path = Field(default=False, alias="AGENTIC_DEBUG")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
