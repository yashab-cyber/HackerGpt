import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.assistant import handle_chat
from app.agents.pipeline import load_scope_context, run_reporting_agent
from app.api.deps import client_ip, get_current_user, require_role
from app.core.database import get_db
from app.core.storage import get_storage
from app.integrations.llm import LLMClient, resolve_llm_config
from app.models.assessment import Assessment
from app.models.collab import Conversation, Message, Report
from app.models.execution import ToolExecution
from app.models.identity import Integration, User
from app.schemas.common import ChatRequest, ReportCreateRequest, ToolExecuteRequest
from app.security.audit import record_audit
from app.security.scope_validator import ScopeValidator
from app.tools.executor import tool_executor
from app.tools.registry import tool_registry

router = APIRouter(tags=["ai-tools-reports"])


# --- AI Assistant ---
@router.get("/ai/status")
async def ai_status(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    int_res = await db.execute(select(Integration).where(Integration.organization_id == user.organization_id))
    llm = LLMClient(resolve_llm_config(list(int_res.scalars().all())))
    return llm.status_dict()


@router.post("/ai/chat")
async def ai_chat(
    body: ChatRequest,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await handle_chat(
            db,
            organization_id=user.organization_id,
            user_id=user.id,
            message_text=body.message,
            conversation_id=body.conversation_id,
            assessment_id=body.assessment_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/ai/conversations")
async def list_conversations(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Conversation)
            .where(Conversation.organization_id == user.organization_id, Conversation.user_id == user.id)
            .order_by(desc(Conversation.updated_at))
        )
    ).scalars().all()
    return [
        {
            "id": str(c.id),
            "title": c.title,
            "assessment_id": str(c.assessment_id) if c.assessment_id else None,
            "updated_at": c.updated_at,
        }
        for c in rows
    ]


@router.get("/ai/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        await db.execute(
            select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)
        )
    ).scalars().all()
    return {
        "id": str(conv.id),
        "title": conv.title,
        "assessment_id": str(conv.assessment_id) if conv.assessment_id else None,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "metadata": json.loads(m.metadata_json or "{}"),
                "created_at": m.created_at,
            }
            for m in msgs
        ],
    }


@router.delete("/ai/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    await db.delete(conv)
    await db.commit()
    return {"ok": True}


# --- Tools ---
@router.get("/tools")
async def list_tools(refresh: bool = False, user: User = Depends(get_current_user)):
    return tool_registry.list_with_status(force=refresh)


@router.get("/tools/{tool_id}")
async def get_tool(tool_id: str, user: User = Depends(get_current_user)):
    rows = {r["tool_id"]: r for r in tool_registry.list_with_status()}
    if tool_id not in rows:
        raise HTTPException(status_code=404, detail="Tool not found.")
    return rows[tool_id]


@router.get("/tools/{tool_id}/status")
async def get_tool_status(tool_id: str, user: User = Depends(get_current_user)):
    avail = tool_registry.probe_tool(tool_id, force=True)
    if avail.install_status == "unknown":
        raise HTTPException(status_code=404, detail="Tool not found.")
    return {
        "tool_id": avail.tool_id,
        "installed": avail.installed,
        "install_status": avail.install_status,
        "version": avail.version,
        "binary_path": avail.binary_path,
        "status_detail": avail.status_detail,
    }


@router.post("/tools/{tool_id}/execute")
async def execute_tool_endpoint(
    tool_id: str,
    body: ToolExecuteRequest,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    assessment = (
        await db.execute(
            select(Assessment).where(
                Assessment.id == body.assessment_id,
                Assessment.organization_id == user.organization_id,
                Assessment.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    spec = tool_registry.get_spec(tool_id)
    if spec is None:
        raise HTTPException(status_code=404, detail="Tool not found in allowlist.")

    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    te_id = uuid.uuid4()
    te = ToolExecution(
        id=te_id,
        organization_id=user.organization_id,
        assessment_id=assessment.id,
        requested_by=user.id,
        tool_id=tool_id,
        target=body.target,
        status="running",
        risk_level=spec.risk_level,
        parameters_json=json.dumps(body.parameters),
        started_at=datetime.now(UTC),
    )
    db.add(te)
    await db.flush()

    res = await tool_executor.execute(
        execution_id=str(te.id),
        tool_id=tool_id,
        target=body.target,
        scope_validator=validator,
        parameters=body.parameters,
        approved=False,  # Direct ad-hoc API calls never bypass approval gate for active/intrusive tools
        assessment_id=str(assessment.id),
    )
    te.status = res.status
    te.argv_preview = res.argv_preview
    te.stdout_preview = res.stdout[:4000]
    te.stderr_preview = res.stderr[:2000]
    te.parsed_output_json = json.dumps(res.parsed, default=str)[:16000]
    te.exit_code = res.exit_code
    te.duration_ms = res.duration_ms
    te.error_message = res.error_message or None
    te.completed_at = datetime.now(UTC)

    await record_audit(
        db, action="tool.executed", resource_type="tool", resource_id=tool_id,
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        status="success" if res.ok else res.status,
        details={"target": body.target, "execution_id": str(te.id)},
    )
    await db.commit()
    return {
        "execution_id": str(te.id),
        "tool_id": tool_id,
        "status": res.status,
        "ok": res.ok,
        "argv_preview": res.argv_preview,
        "parsed": res.parsed,
        "error_message": res.error_message,
        "duration_ms": res.duration_ms,
    }


# --- Reports ---
@router.post("/reports", status_code=201)
async def create_report(
    body: ReportCreateRequest,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    assessment = (
        await db.execute(
            select(Assessment).where(
                Assessment.id == body.assessment_id,
                Assessment.organization_id == user.organization_id,
                Assessment.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    result = await run_reporting_agent(db, assessment, body.report_format, body.title, user.id)
    await record_audit(
        db, action="report.generated", resource_type="report", resource_id=result["id"],
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"format": body.report_format, "assessment_id": str(assessment.id)},
    )
    await db.commit()
    return result


@router.get("/reports")
async def list_reports(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Report).where(Report.organization_id == user.organization_id).order_by(desc(Report.created_at))
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "assessment_id": str(r.assessment_id),
            "title": r.title,
            "report_format": r.report_format,
            "executive_summary": r.executive_summary,
            "size_bytes": r.size_bytes,
            "sha256": r.sha256,
            "summary_metrics": json.loads(r.summary_metrics_json or "{}"),
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/reports/{report_id}")
async def get_report(
    report_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    r = (
        await db.execute(
            select(Report).where(Report.id == report_id, Report.organization_id == user.organization_id)
        )
    ).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return {
        "id": str(r.id),
        "assessment_id": str(r.assessment_id),
        "title": r.title,
        "report_format": r.report_format,
        "executive_summary": r.executive_summary,
        "size_bytes": r.size_bytes,
        "sha256": r.sha256,
        "summary_metrics": json.loads(r.summary_metrics_json or "{}"),
        "created_at": r.created_at,
    }


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    r = (
        await db.execute(
            select(Report).where(Report.id == report_id, Report.organization_id == user.organization_id)
        )
    ).scalar_one_or_none()
    if r is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    mime_map = {
        "pdf": "application/pdf",
        "html": "text/html; charset=utf-8",
        "json": "application/json",
        "csv": "text/csv; charset=utf-8",
    }
    try:
        data = get_storage().get_bytes(r.artifact_key)
    except Exception:
        raise HTTPException(status_code=404, detail="Report artifact file missing from storage.") from None
    return Response(
        content=data,
        media_type=mime_map.get(r.report_format, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="hackergpt-report-{r.id}.{r.report_format}"'},
    )
