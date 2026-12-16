"""System Activity Dashboard & Privacy Data Wipe endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import (
    AutomationAuditRecord,
    MemoryRecord,
    ProjectRecord,
    ScreenAnalysisRecord,
    UsageTelemetryRecord,
    get_db,
)
from ..services.memory_service import delete_all_local_data
from .deps import verify_api_token

router = APIRouter(prefix="/api/v1/system", tags=["system"], dependencies=[Depends(verify_api_token)])


class WipeRequest(BaseModel):
    confirm_phrase: str


@router.get("/dashboard")
async def system_dashboard_endpoint(db: AsyncSession = Depends(get_db)) -> dict:
    memories_count = (await db.execute(select(func.count(MemoryRecord.id)))).scalar_one()
    screens_count = (await db.execute(select(func.count(ScreenAnalysisRecord.id)))).scalar_one()
    projects_count = (await db.execute(select(func.count(ProjectRecord.id)))).scalar_one()
    audits_count = (await db.execute(select(func.count(AutomationAuditRecord.id)))).scalar_one()
    telemetry_rows = (
        await db.execute(select(UsageTelemetryRecord).order_by(UsageTelemetryRecord.created_at.desc()).limit(15))
    ).scalars().all()

    return {
        "counts": {
            "memories": memories_count,
            "screen_analyses": screens_count,
            "projects": projects_count,
            "automation_audits": audits_count,
        },
        "recent_ai_events": [
            {
                "id": t.id,
                "provider": t.provider,
                "model_id": t.model_id,
                "route_target": t.route_target,
                "tokens": t.prompt_tokens + t.completion_tokens,
                "latency_ms": t.latency_ms,
                "offline_fallback": t.offline_fallback,
                "created_at": t.created_at,
            }
            for t in telemetry_rows
        ],
    }


@router.post("/wipe")
async def wipe_all_data_endpoint(
    payload: WipeRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    if payload.confirm_phrase != "DELETE_ALL_NOVADROID_DATA":
        raise HTTPException(
            status_code=400,
            detail="Confirmation phrase must equal 'DELETE_ALL_NOVADROID_DATA'.",
        )
    deleted_counts = await delete_all_local_data(db)
    return {"wiped": True, "deleted_counts": deleted_counts}
