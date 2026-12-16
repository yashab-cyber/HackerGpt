"""WebSocket streaming tests for NovaDroid backend."""

import pytest
from starlette.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def test_websocket_ping_and_streaming_chat(tmp_path, monkeypatch):
    db_file = tmp_path / "ws_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    monkeypatch.setenv("NOVADROID_API_TOKEN", "")
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        with client.websocket_connect("/ws/assistant") as ws:
            hello = ws.receive_json()
            assert hello["event"] == "connected"

            ws.send_json({"type": "ping"})
            pong = ws.receive_json()
            assert pong["event"] == "pong"

            ws.send_json(
                {
                    "type": "chat",
                    "payload": {"message": "Open settings wifi", "offline_mode": True},
                }
            )
            events = []
            while True:
                ev = ws.receive_json()
                events.append(ev)
                if ev["event"] == "chat_done":
                    break
            assert any(e["event"] == "chat_chunk" for e in events)
            done = events[-1]["data"]
            assert done["route_target"] == "local"
            assert any(a["action_type"] == "open_settings" for a in done["proposed_actions"])

    get_settings.cache_clear()
