"""Real-time WebSocket endpoint for streaming chat and live telemetry."""

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..config import get_settings
from ..db.database import get_db
from ..schemas import ChatRequest
from ..services.hybrid_router import process_chat
from ..services.ws_hub import ws_hub

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/assistant")
async def assistant_websocket(ws: WebSocket) -> None:
    settings = get_settings()
    expected = settings.novadroid_api_token.strip()
    if expected:
        token = ws.query_params.get("token", "")
        if token != expected:
            await ws.close(code=1008)
            return

    await ws_hub.connect(ws)
    await ws_hub.send_event(ws, "connected", {"status": "ready", "service": "NovaDroid"})

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            action = msg.get("type", "chat")

            if action == "ping":
                await ws_hub.send_event(ws, "pong", {"ok": True})
                continue

            if action == "chat":
                chat_req = ChatRequest(**msg.get("payload", {}))
                async for db in get_db():
                    resp = await process_chat(db, chat_req, settings)
                    words = resp.reply.split(" ")
                    for idx in range(0, len(words), 6):
                        chunk = " ".join(words[idx : idx + 6])
                        await ws_hub.send_event(
                            ws,
                            "chat_chunk",
                            {"conversation_id": resp.conversation_id, "delta": chunk + " "},
                        )
                    await ws_hub.send_event(ws, "chat_done", resp.model_dump(mode="json"))
                    break
    except WebSocketDisconnect:
        ws_hub.disconnect(ws)
