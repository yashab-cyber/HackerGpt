"""Persistent 9-stage assessment workflow state machine and crash recovery."""

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessment import Assessment
from app.models.execution import AgentExecution, ToolExecution

STAGES: tuple[str, ...] = (
    "initialized",
    "scope_validated",
    "reconnaissance",
    "planning",
    "awaiting_approval",
    "security_testing",
    "ai_analysis",
    "safe_validation",
    "reporting",
    "remediation_tracking",
)

STAGE_INDEX: dict[str, int] = {s: idx for idx, s in enumerate(STAGES)}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "initialized": {"scope_validated", "initialized"},
    "scope_validated": {"reconnaissance", "planning", "scope_validated"},
    "reconnaissance": {"planning", "reconnaissance", "scope_validated"},
    "planning": {"awaiting_approval", "security_testing", "ai_analysis", "planning"},
    "awaiting_approval": {"security_testing", "planning", "ai_analysis"},
    "security_testing": {"ai_analysis", "security_testing", "awaiting_approval"},
    "ai_analysis": {"safe_validation", "reporting", "ai_analysis"},
    "safe_validation": {"reporting", "safe_validation", "ai_analysis"},
    "reporting": {"remediation_tracking", "reporting"},
    "remediation_tracking": {"remediation_tracking", "reconnaissance", "planning", "reporting"},
}


def can_transition(current_stage: str, next_stage: str) -> bool:
    if next_stage not in STAGE_INDEX:
        return False
    return next_stage in ALLOWED_TRANSITIONS.get(current_stage, set())


async def recover_interrupted_executions(db: AsyncSession) -> dict[str, int]:
    """On server startup, mark stale running executions as interrupted rather than blindly retrying."""
    res_tools = await db.execute(
        update(ToolExecution)
        .where(ToolExecution.status.in_(["running", "queued"]))
        .values(status="interrupted", error_message="Marked interrupted after service restart; review before re-running.")
    )
    res_agents = await db.execute(
        update(AgentExecution)
        .where(AgentExecution.status == "running")
        .values(status="interrupted", error_message="Marked interrupted after service restart.")
    )
    res_assess = await db.execute(
        update(Assessment)
        .where(Assessment.status == "running")
        .values(status="interrupted")
    )
    await db.commit()
    return {
        "tools_interrupted": res_tools.rowcount or 0,
        "agents_interrupted": res_agents.rowcount or 0,
        "assessments_interrupted": res_assess.rowcount or 0,
    }
