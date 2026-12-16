"""Pytest fixtures providing isolated temporary SQLite DB and FastAPI AsyncClient."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import get_settings
from app.db.database import init_db, reset_engine
from app.main import create_app


@pytest.fixture
async def api_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_novadroid.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    monkeypatch.setenv("NOVADROID_API_TOKEN", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    await reset_engine()
    await init_db(f"sqlite+aiosqlite:///{db_file}")

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        yield client

    await reset_engine()
    get_settings.cache_clear()
