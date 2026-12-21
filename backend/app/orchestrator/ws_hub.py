"""WebSocket hub for streaming live assessment execution updates."""

import asyncio
import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class AssessmentWSHub:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, assessment_id: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections[assessment_id].add(ws)

    async def disconnect(self, assessment_id: str, ws: WebSocket) -> None:
        async with self._lock:
            self._connections[assessment_id].discard(ws)
            if not self._connections[assessment_id]:
                self._connections.pop(assessment_id, None)

    async def broadcast(self, assessment_id: str, event_type: str, payload: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._connections.get(assessment_id, ()))
        if not targets:
            return
        message = json.dumps({"event": event_type, "assessment_id": assessment_id, "data": payload}, default=str)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections[assessment_id].discard(ws)


ws_hub = AssessmentWSHub()
