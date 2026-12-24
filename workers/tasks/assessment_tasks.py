"""Celery tasks delegating authorized HackerGPT assessments to the async orchestrator."""

import asyncio
import uuid

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.assessment import Assessment


@celery_app.task(name="hackergpt.run_recon", bind=True, max_retries=0)
def task_run_recon(self, assessment_id: str, user_id: str | None = None) -> dict:
    async def _run():
        from app.agents.pipeline import run_recon_agent

        async with AsyncSessionLocal() as db:
            assessment = await db.get(Assessment, uuid.UUID(assessment_id))
            if assessment is None:
                return {"ok": False, "error": "Assessment not found"}
            return await run_recon_agent(db, assessment, uuid.UUID(user_id) if user_id else None)

    return asyncio.run(_run())


@celery_app.task(name="hackergpt.run_intel", bind=True, max_retries=0)
def task_run_intel(self, assessment_id: str) -> dict:
    async def _run():
        from app.agents.pipeline import run_intel_agent

        async with AsyncSessionLocal() as db:
            assessment = await db.get(Assessment, uuid.UUID(assessment_id))
            if assessment is None:
                return {"ok": False, "error": "Assessment not found"}
            return await run_intel_agent(db, assessment)

    return asyncio.run(_run())
