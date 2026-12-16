"""Async SQLAlchemy engine management and default model catalog seeding."""

import json
from typing import AsyncGenerator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from ..config import get_settings
from .models import Base, ModelRegistryRecord

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None

DEFAULT_MODELS = [
    {
        "id": "nova-core-offline",
        "display_name": "NovaCore On-Device (Always Available)",
        "provider": "novadroid-local",
        "runtime_kind": "local",
        "parameter_size": "Embedded",
        "quantization": "INT4/Heuristic",
        "size_mb": 12,
        "capabilities_json": json.dumps(["offline", "rag", "intent-routing", "summarization"]),
        "download_url": "",
        "sha256": "",
        "is_active": True,
        "is_downloaded": True,
    },
    {
        "id": "qwen2.5-1.5b-instruct-q4",
        "display_name": "Qwen 2.5 1.5B Instruct (GGUF Q4_K_M)",
        "provider": "llama.cpp / ollama",
        "runtime_kind": "local",
        "parameter_size": "1.5B",
        "quantization": "Q4_K_M",
        "size_mb": 986,
        "capabilities_json": json.dumps(["offline", "chat", "tool-calling", "summarization"]),
        "download_url": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "sha256": "",
        "is_active": False,
        "is_downloaded": False,
    },
    {
        "id": "llama-3.2-3b-instruct-q4",
        "display_name": "Llama 3.2 3B Instruct (GGUF Q4_K_M)",
        "provider": "llama.cpp / ollama",
        "runtime_kind": "local",
        "parameter_size": "3B",
        "quantization": "Q4_K_M",
        "size_mb": 2019,
        "capabilities_json": json.dumps(["offline", "chat", "reasoning", "summarization"]),
        "download_url": "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "sha256": "",
        "is_active": False,
        "is_downloaded": False,
    },
    {
        "id": "gemma-2-2b-it-q4",
        "display_name": "Gemma 2 2B Instruct (GGUF Q4_K_M)",
        "provider": "llama.cpp / mediapipe",
        "runtime_kind": "local",
        "parameter_size": "2B",
        "quantization": "Q4_K_M",
        "size_mb": 1620,
        "capabilities_json": json.dumps(["offline", "chat", "screen-summary"]),
        "download_url": "https://huggingface.co/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf",
        "sha256": "",
        "is_active": False,
        "is_downloaded": False,
    },
    {
        "id": "gpt-4o-mini",
        "display_name": "OpenAI GPT-4o Mini",
        "provider": "openai",
        "runtime_kind": "cloud",
        "parameter_size": "Cloud",
        "quantization": "FP16",
        "size_mb": 0,
        "capabilities_json": json.dumps(["reasoning", "vision", "tool-calling", "rag"]),
        "download_url": "",
        "sha256": "",
        "is_active": True,
        "is_downloaded": True,
    },
    {
        "id": "claude-3-5-haiku-latest",
        "display_name": "Anthropic Claude 3.5 Haiku",
        "provider": "anthropic",
        "runtime_kind": "cloud",
        "parameter_size": "Cloud",
        "quantization": "FP16",
        "size_mb": 0,
        "capabilities_json": json.dumps(["reasoning", "coding", "long-context", "rag"]),
        "download_url": "",
        "sha256": "",
        "is_active": False,
        "is_downloaded": True,
    },
    {
        "id": "gemini-2.0-flash",
        "display_name": "Google Gemini 2.0 Flash",
        "provider": "gemini",
        "runtime_kind": "cloud",
        "parameter_size": "Cloud",
        "quantization": "FP16",
        "size_mb": 0,
        "capabilities_json": json.dumps(["reasoning", "multimodal", "fast", "rag"]),
        "download_url": "",
        "sha256": "",
        "is_active": False,
        "is_downloaded": True,
    },
]


def _get_engine(database_url: str | None = None) -> AsyncEngine:
    global _engine, _session_factory
    if _engine is None:
        url = database_url or get_settings().database_url
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_async_engine(url, echo=False, future=True, connect_args=connect_args)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


async def reset_engine() -> None:
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


async def init_db(database_url: str | None = None) -> None:
    engine = _get_engine(database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    assert _session_factory is not None
    async with _session_factory() as session:
        existing = (await session.execute(select(ModelRegistryRecord.id))).scalars().all()
        existing_set = set(existing)
        for model_data in DEFAULT_MODELS:
            if model_data["id"] not in existing_set:
                session.add(ModelRegistryRecord(**model_data))
        await session.commit()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    if _session_factory is None:
        await init_db()
    assert _session_factory is not None
    async with _session_factory() as session:
        yield session
