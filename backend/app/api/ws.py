import uuid

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import decode_token
from app.models.assessment import Assessment
from app.models.identity import User
from app.orchestrator.ws_hub import ws_hub

router = APIRouter()


@router.websocket("/api/v1/ws/assessments/{assessment_id}")
async def assessment_ws(websocket: WebSocket, assessment_id: str, token: str = ""):
    if not token:
        await websocket.close(code=4401)
        return
    try:
        payload = decode_token(token, expected_type="access")
        user_id = uuid.UUID(str(payload["sub"]))
        a_id = uuid.UUID(assessment_id)
    except (jwt.PyJWTError, ValueError, KeyError):
        await websocket.close(code=4401)
        return

    async with AsyncSessionLocal() as db:
        user = await db.get(User, user_id)
        if user is None or not user.is_active:
            await websocket.close(code=4401)
            return
        assessment = (
            await db.execute(
                select(Assessment).where(
                    Assessment.id == a_id,
                    Assessment.organization_id == user.organization_id,
                    Assessment.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if assessment is None:
            await websocket.close(code=4404)
            return

    await ws_hub.connect(assessment_id, websocket)
    try:
        await websocket.send_json({"event": "connected", "assessment_id": assessment_id})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        await ws_hub.disconnect(assessment_id, websocket)
