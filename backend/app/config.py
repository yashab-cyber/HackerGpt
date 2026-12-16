"""Application configuration via environment variables."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NovaDroid Backend API"
    app_version: str = "1.0.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000

    # Supports PostgreSQL (postgresql+asyncpg://user:pass@host:5432/novadroid)
    # or zero-config local SQLite (sqlite+aiosqlite:///./novadroid.db)
    database_url: str = "sqlite+aiosqlite:///./novadroid.db"

    # Optional static API token for authenticating mobile clients
    novadroid_api_token: str = ""
    cors_origins: List[str] = ["*"]

    # Cloud LLM provider keys (optional; offline mode works without them)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_default_model: str = "gpt-4o-mini"

    anthropic_api_key: str = ""
    anthropic_default_model: str = "claude-3-5-haiku-latest"

    gemini_api_key: str = ""
    gemini_default_model: str = "gemini-2.0-flash"

    # Local inference server (Ollama / llama.cpp OpenAI-compatible)
    ollama_base_url: str = "http://127.0.0.1:11434"
    local_default_model: str = "qwen2.5:3b-instruct"

    # Privacy & resource bounds
    allow_cloud_screen_analysis: bool = False
    max_short_term_messages: int = 24
    max_upload_bytes: int = 10 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
