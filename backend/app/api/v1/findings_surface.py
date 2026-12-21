import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.pipeline import run_validation_agent
from app.api.deps import client_ip, get_current_user, require_role
from app.core.database import get_db
from app.models.assessment import Assessment
from app.models.attack_surface import Asset, IPAddress, Service, Subdomain, Technology
from app.models.findings import Evidence, Finding, RemediationTask
from app.models.identity import User
from app.schemas.common import FindingUpdate, RemediationTaskCreate, RemediationTaskUpdate
from app.security.audit import record_audit

router = APIRouter(tags=["findings-and-surface"])


def _serialize_finding(f: Finding, evs: list[Evidence] | None = None, tasks: list[RemediationTask] | None = None) -> dict:
    return {
        "id": str(f.id),
        "assessment_id": str(f.assessment_id),
        "title": f.title,
        "severity": f.severity,
        "cvss_score": f.cvss_score,
        "cvss_vector": f.cvss_vector,
        "confidence": f.confidence,
        "validation_status": f.validation_status,
        "remediation_status": f.remediation_status,
        "affected_asset": f.affected_asset,
        "affected_endpoint": f.affected_endpoint,
        "cwe_id": f.cwe_id,
        "cve_id": f.cve_id,
        "in_cisa_kev": f.in_cisa_kev,
        "source_tool": f.source_tool,
        "description": f.description,
        "impact": f.impact,
        "safe_reproduction": f.safe_reproduction,
        "remediation": f.remediation,
        "references": json.loads(f.references_json or "[]"),
        "validated_at": f.validated_at,
        "created_at": f.created_at,
        "evidence": [
            {
                "id": str(e.id), "evidence_type": e.evidence_type, "title": e.title,
                "content": e.content, "sha256": e.sha256, "created_at": e.created_at,
            }
            for e in (evs or [])
        ],
        "remediation_tasks": [
            {
                "id": str(t.id), "title": t.title, "notes": t.notes, "status": t.status,
                "due_date": t.due_date, "completed_at": t.completed_at, "created_at": t.created_at,
            }
            for t in (tasks or [])
        ],
    }


@router.get("/findings")
async def list_findings(
    severity: str | None = None,
    status_filter: str | None = None,
    assessment_id: uuid.UUID | None = None,
    search: str | None = None,
    limit: int = 100,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = select(Finding).where(
        Finding.organization_id == user.organization_id,
        Finding.deleted_at.is_(None),
    )
    if severity:
        q = q.where(Finding.severity == severity.lower())
    if status_filter:
        q = q.where(Finding.remediation_status == status_filter.lower())
    if assessment_id:
        q = q.where(Finding.assessment_id == assessment_id)
    if search:
        term = f"%{search.strip()}%"
        q = q.where(Finding.title.ilike(term) | Finding.affected_asset.ilike(term))
    q = q.order_by(desc(Finding.cvss_score), desc(Finding.created_at)).limit(min(limit, 500))
    return [_serialize_finding(f) for f in (await db.execute(q)).scalars().all()]


@router.get("/findings/{finding_id}")
async def get_finding(
    finding_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    f = (
        await db.execute(
            select(Finding).where(
                Finding.id == finding_id,
                Finding.organization_id == user.organization_id,
                Finding.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if f is None:
        raise HTTPException(status_code=404, detail="Finding not found.")
    evs = list((await db.execute(select(Evidence).where(Evidence.finding_id == f.id))).scalars().all())
    tasks = list((await db.execute(select(RemediationTask).where(RemediationTask.finding_id == f.id))).scalars().all())
    return _serialize_finding(f, evs, tasks)


@router.patch("/findings/{finding_id}")
async def update_finding(
    finding_id: uuid.UUID,
    body: FindingUpdate,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    f = (
        await db.execute(
            select(Finding).where(
                Finding.id == finding_id,
                Finding.organization_id == user.organization_id,
                Finding.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if f is None:
        raise HTTPException(status_code=404, detail="Finding not found.")
    if body.severity is not None:
        f.severity = body.severity
    if body.remediation_status is not None:
        f.remediation_status = body.remediation_status
    if body.validation_status is not None:
        f.validation_status = body.validation_status
    if body.remediation is not None:
        f.remediation = body.remediation
    await record_audit(
        db, action="finding.updated", resource_type="finding", resource_id=str(f.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details=body.model_dump(exclude_none=True),
    )
    await db.commit()
    return _serialize_finding(f)


@router.post("/findings/{finding_id}/validate")
async def validate_single_finding(
    finding_id: uuid.UUID,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    f = (
        await db.execute(
            select(Finding).where(
                Finding.id == finding_id,
                Finding.organization_id == user.organization_id,
                Finding.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if f is None:
        raise HTTPException(status_code=404, detail="Finding not found.")
    assessment = await db.get(Assessment, f.assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Parent assessment not found.")
    result = await run_validation_agent(db, assessment, finding_id=f.id)
    await db.refresh(f)
    return {"result": result, "finding": _serialize_finding(f)}


@router.post("/findings/{finding_id}/remediation", status_code=201)
async def create_remediation_task(
    finding_id: uuid.UUID,
    body: RemediationTaskCreate,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    f = (
        await db.execute(
            select(Finding).where(
                Finding.id == finding_id,
                Finding.organization_id == user.organization_id,
                Finding.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if f is None:
        raise HTTPException(status_code=404, detail="Finding not found.")
    task = RemediationTask(
        organization_id=user.organization_id,
        finding_id=f.id,
        assigned_to=user.id,
        title=body.title.strip(),
        notes=body.notes.strip(),
        due_date=body.due_date,
    )
    db.add(task)
    await db.commit()
    return {
        "id": str(task.id), "title": task.title, "notes": task.notes,
        "status": task.status, "due_date": task.due_date,
    }


@router.patch("/remediation/{task_id}")
async def update_remediation_task(
    task_id: uuid.UUID,
    body: RemediationTaskUpdate,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    task = (
        await db.execute(
            select(RemediationTask).where(
                RemediationTask.id == task_id,
                RemediationTask.organization_id == user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Remediation task not found.")
    if body.status is not None:
        task.status = body.status
        if body.status == "fixed":
            task.completed_at = datetime.now(UTC)
    if body.notes is not None:
        task.notes = body.notes
    if body.due_date is not None:
        task.due_date = body.due_date
    await db.commit()
    return {"id": str(task.id), "status": task.status, "completed_at": task.completed_at}


@router.get("/assets")
async def list_attack_surface(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org = user.organization_id
    assets = (await db.execute(select(Asset).where(Asset.organization_id == org).order_by(desc(Asset.created_at)).limit(200))).scalars().all()
    subdomains = (await db.execute(select(Subdomain).where(Subdomain.organization_id == org).limit(200))).scalars().all()
    ips = (await db.execute(select(IPAddress).where(IPAddress.organization_id == org).limit(200))).scalars().all()
    services = (await db.execute(select(Service).where(Service.organization_id == org).limit(200))).scalars().all()
    techs = (await db.execute(select(Technology).where(Technology.organization_id == org).limit(200))).scalars().all()
    return {
        "assets": [
            {
                "id": str(a.id), "assessment_id": str(a.assessment_id), "asset_type": a.asset_type,
                "hostname": a.hostname, "url": a.url, "status_code": a.status_code, "title": a.title,
            }
            for a in assets
        ],
        "subdomains": [{"id": str(s.id), "hostname": s.hostname, "source": s.source, "in_scope": s.in_scope} for s in subdomains],
        "ips": [{"id": str(i.id), "address": i.address, "ip_version": i.ip_version, "hostname": i.hostname} for i in ips],
        "services": [
            {
                "id": str(sv.id), "ip_address": sv.ip_address, "port": sv.port, "protocol": sv.protocol,
                "service_name": sv.service_name, "product": sv.product, "version": sv.version, "state": sv.state,
            }
            for sv in services
        ],
        "technologies": [
            {"id": str(t.id), "name": t.name, "category": t.category, "version": t.version, "confidence": t.confidence}
            for t in techs
        ],
    }
