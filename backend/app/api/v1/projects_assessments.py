import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.pipeline import (
    generate_assessment_plan,
    load_scope_context,
    run_intel_agent,
    run_network_assessment_agent,
    run_recon_agent,
    run_validation_agent,
    run_web_assessment_agent,
)
from app.api.deps import client_ip, get_current_user, require_role
from app.core.database import get_db
from app.models.assessment import Assessment, AssessmentScope, AuthorizedTarget, Project
from app.models.attack_surface import Asset, IPAddress, Service, Subdomain, Technology
from app.models.collab import ApprovalRequest, AuditLog
from app.models.execution import AgentExecution, ToolExecution
from app.models.findings import Evidence, Finding
from app.models.identity import User
from app.orchestrator.ws_hub import ws_hub
from app.schemas.common import (
    ApprovalDecisionRequest,
    AssessmentCreate,
    ProjectCreate,
    ProjectUpdate,
    ScopeUpdate,
    TargetInput,
)
from app.security.audit import record_audit
from app.security.scope_validator import ScopeValidator, normalize_target_entry
from app.tools.executor import cancel_active_process

router = APIRouter(tags=["projects-and-assessments"])


def _infer_target_type(val: str) -> str:
    s = val.strip()
    if s.startswith(("http://", "https://")):
        return "url"
    if s.startswith("*."):
        return "wildcard_domain"
    if "/" in s:
        return "cidr"
    import ipaddress

    try:
        ipaddress.ip_address(s)
        return "ip"
    except ValueError:
        return "domain"


def _serialize_project(p: Project, assessment_count: int = 0) -> dict:
    return {
        "id": str(p.id),
        "name": p.name,
        "description": p.description,
        "environment": p.environment,
        "is_archived": p.is_archived,
        "assessment_count": assessment_count,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


@router.get("/projects")
async def list_projects(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(Project)
        .where(Project.organization_id == user.organization_id, Project.deleted_at.is_(None))
        .order_by(desc(Project.created_at))
    )
    rows = []
    for p in res.scalars().all():
        cnt = await db.scalar(
            select(func.count(Assessment.id)).where(Assessment.project_id == p.id, Assessment.deleted_at.is_(None))
        )
        rows.append(_serialize_project(p, int(cnt or 0)))
    return rows


@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(
    body: ProjectCreate,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    proj = Project(
        organization_id=user.organization_id,
        created_by=user.id,
        name=body.name.strip(),
        description=body.description.strip(),
        environment=body.environment,
    )
    db.add(proj)
    await db.flush()
    await record_audit(
        db, action="project.created", resource_type="project", resource_id=str(proj.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"name": proj.name},
    )
    await db.commit()
    return _serialize_project(proj, 0)


@router.get("/projects/{project_id}")
async def get_project(
    project_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    proj = (
        await db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.organization_id == user.organization_id,
                Project.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    cnt = await db.scalar(
        select(func.count(Assessment.id)).where(Assessment.project_id == proj.id, Assessment.deleted_at.is_(None))
    )
    return _serialize_project(proj, int(cnt or 0))


@router.patch("/projects/{project_id}")
async def update_project(
    project_id: uuid.UUID,
    body: ProjectUpdate,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    proj = (
        await db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.organization_id == user.organization_id,
                Project.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    if body.name is not None:
        proj.name = body.name.strip()
    if body.description is not None:
        proj.description = body.description.strip()
    if body.environment is not None:
        proj.environment = body.environment
    if body.is_archived is not None:
        proj.is_archived = body.is_archived
    await db.commit()
    return _serialize_project(proj)


@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    proj = (
        await db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.organization_id == user.organization_id,
                Project.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    proj.deleted_at = datetime.now(UTC)
    await record_audit(
        db, action="project.deleted", resource_type="project", resource_id=str(proj.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True}


async def _get_org_assessment(db: AsyncSession, assessment_id: uuid.UUID, org_id: uuid.UUID) -> Assessment:
    a = (
        await db.execute(
            select(Assessment).where(
                Assessment.id == assessment_id,
                Assessment.organization_id == org_id,
                Assessment.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if a is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return a


def _serialize_assessment_summary(a: Assessment, counts: dict[str, int] | None = None) -> dict:
    return {
        "id": str(a.id),
        "project_id": str(a.project_id),
        "name": a.name,
        "objective": a.objective,
        "primary_target": a.primary_target,
        "stage": a.stage,
        "status": a.status,
        "intensity": a.intensity,
        "schedule_cron": a.schedule_cron,
        "authorization_confirmed": a.authorization_confirmed,
        "authorization_statement": a.authorization_statement,
        "authorized_by": a.authorized_by,
        "authorized_at": a.authorized_at,
        "plan": json.loads(a.plan_json or "{}"),
        "analysis_summary": json.loads(a.analysis_summary_json or "{}"),
        "counts": counts or {},
        "created_at": a.created_at,
        "updated_at": a.updated_at,
    }


@router.get("/assessments")
async def list_assessments(
    project_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = select(Assessment).where(
        Assessment.organization_id == user.organization_id, Assessment.deleted_at.is_(None)
    )
    if project_id:
        q = q.where(Assessment.project_id == project_id)
    q = q.order_by(desc(Assessment.created_at))
    rows = []
    for a in (await db.execute(q)).scalars().all():
        f_cnt = await db.scalar(
            select(func.count(Finding.id)).where(Finding.assessment_id == a.id, Finding.deleted_at.is_(None))
        )
        as_cnt = await db.scalar(select(func.count(Asset.id)).where(Asset.assessment_id == a.id))
        rows.append(_serialize_assessment_summary(a, {"findings": int(f_cnt or 0), "assets": int(as_cnt or 0)}))
    return rows


@router.post("/assessments", status_code=status.HTTP_201_CREATED)
async def create_assessment(
    body: AssessmentCreate,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    proj = (
        await db.execute(
            select(Project).where(
                Project.id == body.project_id,
                Project.organization_id == user.organization_id,
                Project.deleted_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    target_inputs = list(body.targets)
    if not target_inputs:
        target_inputs = [TargetInput(target_type=_infer_target_type(body.primary_target), value=body.primary_target)]  # type: ignore[arg-type]

    normalized_targets = []
    for ti in target_inputs:
        ok, norm, err = normalize_target_entry(ti.target_type, ti.value)
        if not ok:
            raise HTTPException(status_code=400, detail=f"Invalid target '{ti.value}': {err}")
        normalized_targets.append((ti.target_type, norm, ti.notes))

    assessment = Assessment(
        organization_id=user.organization_id,
        project_id=proj.id,
        created_by=user.id,
        name=body.name.strip(),
        objective=body.objective.strip(),
        primary_target=normalized_targets[0][1],
        stage="initialized",
        status="draft",
        intensity=body.intensity,
        schedule_cron=body.schedule_cron,
        authorization_confirmed=body.authorization_confirmed,
        authorization_statement=body.authorization_statement.strip(),
        authorized_by=body.authorized_by.strip() or user.full_name,
        authorized_at=datetime.now(UTC) if body.authorization_confirmed else None,
    )
    db.add(assessment)
    await db.flush()

    scope = AssessmentScope(
        organization_id=user.organization_id,
        assessment_id=assessment.id,
        exclusions_json=json.dumps([e.strip() for e in body.exclusions if e.strip()]),
        allowed_ports_json=json.dumps(body.allowed_ports),
        max_requests_per_min=body.max_requests_per_min,
        allow_active_scanning=body.allow_active_scanning,
        allow_subdomains=body.allow_subdomains,
        allow_local_targets=body.allow_local_targets,
    )
    db.add(scope)
    await db.flush()

    for ttype, norm, notes in normalized_targets:
        db.add(
            AuthorizedTarget(
                organization_id=user.organization_id,
                scope_id=scope.id,
                target_type=ttype,
                value=norm,
                notes=notes,
            )
        )

    await record_audit(
        db, action="assessment.created", resource_type="assessment", resource_id=str(assessment.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"primary_target": assessment.primary_target, "auth_confirmed": assessment.authorization_confirmed},
    )
    await db.commit()
    return _serialize_assessment_summary(assessment)


@router.get("/assessments/{assessment_id}")
async def get_assessment(
    assessment_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    scope = (await db.execute(select(AssessmentScope).where(AssessmentScope.assessment_id == a.id))).scalar_one_or_none()
    targets = []
    if scope:
        t_rows = (await db.execute(select(AuthorizedTarget).where(AuthorizedTarget.scope_id == scope.id))).scalars().all()
        targets = [
            {
                "id": str(t.id),
                "target_type": t.target_type,
                "value": t.value,
                "notes": t.notes,
                "verified": t.verified,
                "verification_detail": t.verification_detail,
            }
            for t in t_rows
        ]
    assets = (await db.execute(select(Asset).where(Asset.assessment_id == a.id))).scalars().all()
    subdomains = (await db.execute(select(Subdomain).where(Subdomain.assessment_id == a.id))).scalars().all()
    ips = (await db.execute(select(IPAddress).where(IPAddress.assessment_id == a.id))).scalars().all()
    services = (await db.execute(select(Service).where(Service.assessment_id == a.id))).scalars().all()
    techs = (await db.execute(select(Technology).where(Technology.assessment_id == a.id))).scalars().all()
    findings = (
        await db.execute(
            select(Finding)
            .where(Finding.assessment_id == a.id, Finding.deleted_at.is_(None))
            .order_by(desc(Finding.cvss_score))
        )
    ).scalars().all()
    evidence = (await db.execute(select(Evidence).where(Evidence.assessment_id == a.id).order_by(desc(Evidence.created_at)))).scalars().all()
    tool_execs = (
        await db.execute(
            select(ToolExecution).where(ToolExecution.assessment_id == a.id).order_by(desc(ToolExecution.created_at))
        )
    ).scalars().all()
    agent_execs = (
        await db.execute(
            select(AgentExecution).where(AgentExecution.assessment_id == a.id).order_by(desc(AgentExecution.created_at))
        )
    ).scalars().all()
    approvals = (
        await db.execute(
            select(ApprovalRequest).where(ApprovalRequest.assessment_id == a.id).order_by(desc(ApprovalRequest.created_at))
        )
    ).scalars().all()
    audits = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.organization_id == user.organization_id, AuditLog.resource_id == str(a.id))
            .order_by(desc(AuditLog.created_at))
            .limit(50)
        )
    ).scalars().all()

    data = _serialize_assessment_summary(a, {"findings": len(findings), "assets": len(assets)})
    data.update(
        {
            "scope": {
                "exclusions": json.loads(scope.exclusions_json or "[]") if scope else [],
                "allowed_ports": json.loads(scope.allowed_ports_json or "[]") if scope else [],
                "max_requests_per_min": scope.max_requests_per_min if scope else 30,
                "allow_active_scanning": scope.allow_active_scanning if scope else False,
                "allow_subdomains": scope.allow_subdomains if scope else True,
                "allow_local_targets": scope.allow_local_targets if scope else False,
                "validated": scope.validated if scope else False,
                "validation_notes": scope.validation_notes if scope else "",
                "targets": targets,
            },
            "assets": [
                {
                    "id": str(x.id), "asset_type": x.asset_type, "hostname": x.hostname,
                    "url": x.url, "status_code": x.status_code, "title": x.title,
                    "discovery_source": x.discovery_source, "metadata": json.loads(x.metadata_json or "{}"),
                }
                for x in assets
            ],
            "subdomains": [{"id": str(x.id), "hostname": x.hostname, "source": x.source, "in_scope": x.in_scope} for x in subdomains],
            "ips": [{"id": str(x.id), "address": x.address, "ip_version": x.ip_version, "hostname": x.hostname} for x in ips],
            "services": [
                {
                    "id": str(x.id), "ip_address": x.ip_address, "port": x.port, "protocol": x.protocol,
                    "state": x.state, "service_name": x.service_name, "product": x.product, "version": x.version,
                }
                for x in services
            ],
            "technologies": [
                {"id": str(x.id), "name": x.name, "category": x.category, "version": x.version, "confidence": x.confidence, "evidence": x.evidence}
                for x in techs
            ],
            "findings": [
                {
                    "id": str(f.id), "title": f.title, "severity": f.severity, "cvss_score": f.cvss_score,
                    "confidence": f.confidence, "validation_status": f.validation_status,
                    "remediation_status": f.remediation_status, "affected_asset": f.affected_asset,
                    "affected_endpoint": f.affected_endpoint, "cwe_id": f.cwe_id, "cve_id": f.cve_id,
                    "in_cisa_kev": f.in_cisa_kev, "source_tool": f.source_tool,
                    "description": f.description, "impact": f.impact,
                    "safe_reproduction": f.safe_reproduction, "remediation": f.remediation,
                }
                for f in findings
            ],
            "evidence": [
                {
                    "id": str(e.id), "finding_id": str(e.finding_id) if e.finding_id else None,
                    "evidence_type": e.evidence_type, "title": e.title, "content": e.content,
                    "sha256": e.sha256, "created_at": e.created_at,
                }
                for e in evidence
            ],
            "tool_executions": [
                {
                    "id": str(te.id), "tool_id": te.tool_id, "target": te.target, "status": te.status,
                    "risk_level": te.risk_level, "argv_preview": te.argv_preview,
                    "stdout_preview": te.stdout_preview[:1500], "stderr_preview": te.stderr_preview[:500],
                    "exit_code": te.exit_code, "duration_ms": te.duration_ms,
                    "error_message": te.error_message, "created_at": te.created_at,
                }
                for te in tool_execs
            ],
            "agent_executions": [
                {
                    "id": str(ae.id), "agent_key": ae.agent_key, "stage": ae.stage, "status": ae.status,
                    "reasoning": ae.reasoning, "error_message": ae.error_message,
                    "output": json.loads(ae.output_json or "{}"), "created_at": ae.created_at,
                }
                for ae in agent_execs
            ],
            "approvals": [
                {
                    "id": str(ap.id), "action_type": ap.action_type, "risk_level": ap.risk_level,
                    "title": ap.title, "rationale": ap.rationale, "status": ap.status,
                    "payload": json.loads(ap.payload_json or "{}"), "decision_note": ap.decision_note,
                    "created_at": ap.created_at, "decided_at": ap.decided_at,
                }
                for ap in approvals
            ],
            "activity_logs": [
                {
                    "id": str(lg.id), "action": lg.action, "status": lg.status,
                    "details": json.loads(lg.details_json or "{}"), "created_at": lg.created_at,
                }
                for lg in audits
            ],
        }
    )
    return data


@router.put("/assessments/{assessment_id}/scope")
async def update_scope(
    assessment_id: uuid.UUID,
    body: ScopeUpdate,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    scope = (await db.execute(select(AssessmentScope).where(AssessmentScope.assessment_id == a.id))).scalar_one_or_none()
    if scope is None:
        raise HTTPException(status_code=404, detail="Scope not found.")
    scope.exclusions_json = json.dumps([e.strip() for e in body.exclusions if e.strip()])
    scope.allowed_ports_json = json.dumps(body.allowed_ports)
    scope.max_requests_per_min = body.max_requests_per_min
    scope.allow_active_scanning = body.allow_active_scanning
    scope.allow_subdomains = body.allow_subdomains
    scope.allow_local_targets = body.allow_local_targets
    scope.validated = False
    await db.commit()
    return {"ok": True}


@router.post("/assessments/{assessment_id}/targets", status_code=201)
async def add_target(
    assessment_id: uuid.UUID,
    body: TargetInput,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    scope = (await db.execute(select(AssessmentScope).where(AssessmentScope.assessment_id == a.id))).scalar_one_or_none()
    if scope is None:
        raise HTTPException(status_code=404, detail="Scope not found.")
    ok, norm, err = normalize_target_entry(body.target_type, body.value)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    tgt = AuthorizedTarget(
        organization_id=user.organization_id, scope_id=scope.id,
        target_type=body.target_type, value=norm, notes=body.notes,
    )
    db.add(tgt)
    scope.validated = False
    await db.commit()
    return {"id": str(tgt.id), "target_type": tgt.target_type, "value": tgt.value}


@router.delete("/assessments/{assessment_id}/targets/{target_id}")
async def remove_target(
    assessment_id: uuid.UUID,
    target_id: uuid.UUID,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    scope = (await db.execute(select(AssessmentScope).where(AssessmentScope.assessment_id == a.id))).scalar_one_or_none()
    if scope is None:
        raise HTTPException(status_code=404, detail="Scope not found.")
    tgt = (
        await db.execute(
            select(AuthorizedTarget).where(AuthorizedTarget.id == target_id, AuthorizedTarget.scope_id == scope.id)
        )
    ).scalar_one_or_none()
    if tgt is None:
        raise HTTPException(status_code=404, detail="Target not found.")
    await db.delete(tgt)
    scope.validated = False
    await db.commit()
    return {"ok": True}


@router.post("/assessments/{assessment_id}/validate-scope")
async def validate_scope_endpoint(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    ctx = await load_scope_context(db, a)
    validator = ScopeValidator(ctx)
    ok_auth, msg_auth = validator.check_authorization()
    if not ok_auth:
        raise HTTPException(status_code=400, detail=msg_auth)

    scope = (await db.execute(select(AssessmentScope).where(AssessmentScope.assessment_id == a.id))).scalar_one()
    t_rows = (await db.execute(select(AuthorizedTarget).where(AuthorizedTarget.scope_id == scope.id))).scalars().all()
    results = []
    all_ok = True
    for t in t_rows:
        ok_t, reason_t = validator.validate_target(t.value, resolve_dns=False)
        t.verified = ok_t
        t.verification_detail = reason_t
        results.append({"value": t.value, "verified": ok_t, "detail": reason_t})
        if not ok_t:
            all_ok = False
    scope.validated = all_ok
    scope.validated_at = datetime.now(UTC)
    scope.validation_notes = "All targets passed scope & SSRF validation." if all_ok else "One or more targets failed validation."
    if all_ok:
        a.stage = "scope_validated"
    await record_audit(
        db, action="assessment.scope_validated", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"validated": all_ok},
    )
    await db.commit()
    return {"validated": all_ok, "stage": a.stage, "targets": results}


@router.post("/assessments/{assessment_id}/recon")
async def trigger_recon(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    ctx = await load_scope_context(db, a)
    ok_auth, reason = ScopeValidator(ctx).check_authorization()
    if not ok_auth:
        raise HTTPException(status_code=400, detail=reason)
    summary = await run_recon_agent(db, a, user.id)
    await record_audit(
        db, action="assessment.recon_executed", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details=summary,
    )
    await db.commit()
    return summary


@router.post("/assessments/{assessment_id}/plan")
async def create_plan(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    try:
        plan = await generate_assessment_plan(db, a, user.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await record_audit(
        db, action="assessment.plan_generated", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"requires_approval": plan["requires_human_approval"]},
    )
    await db.commit()
    return plan


@router.post("/assessments/{assessment_id}/approve")
async def decide_approval(
    assessment_id: uuid.UUID,
    body: ApprovalDecisionRequest,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    q = select(ApprovalRequest).where(
        ApprovalRequest.assessment_id == a.id,
        ApprovalRequest.organization_id == user.organization_id,
        ApprovalRequest.status == "pending",
    )
    if body.approval_id:
        q = q.where(ApprovalRequest.id == body.approval_id)
    ap = (await db.execute(q.order_by(desc(ApprovalRequest.created_at)))).scalars().first()
    if ap is None:
        raise HTTPException(status_code=404, detail="No pending approval request found.")
    ap.status = body.decision
    ap.decision_note = body.decision_note.strip()
    ap.decided_by = user.id
    ap.decided_at = datetime.now(UTC)

    await record_audit(
        db, action=f"assessment.approval_{body.decision}", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"approval_id": str(ap.id), "note": ap.decision_note},
    )

    if body.decision == "rejected":
        a.stage = "planning"
        a.status = "paused"
        await db.commit()
        return {"ok": True, "decision": "rejected"}

    # Execute approved active checks immediately inside scope constraints
    a.stage = "security_testing"
    a.status = "running"
    await db.commit()
    net_res = await run_network_assessment_agent(db, a, approved=True, user_id=user.id)
    web_res = await run_web_assessment_agent(db, a, approved=True, user_id=user.id)
    intel_res = await run_intel_agent(db, a)
    a.status = "completed"
    await db.commit()
    await ws_hub.broadcast(str(a.id), "execution_completed", {"network": net_res, "web": web_res, "intel": intel_res})
    return {"ok": True, "decision": "approved", "network": net_res, "web": web_res, "intel": intel_res}


@router.post("/assessments/{assessment_id}/analyze")
async def trigger_analysis(
    assessment_id: uuid.UUID,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    return await run_intel_agent(db, a)


@router.post("/assessments/{assessment_id}/validate-findings")
async def trigger_validation(
    assessment_id: uuid.UUID,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    return await run_validation_agent(db, a)


@router.post("/assessments/{assessment_id}/pause")
async def pause_assessment(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    a.status = "paused"
    await record_audit(
        db, action="assessment.paused", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True, "status": a.status}


@router.post("/assessments/{assessment_id}/resume")
async def resume_assessment(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    a.status = "draft" if a.stage == "initialized" else "completed"
    await record_audit(
        db, action="assessment.resumed", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True, "status": a.status}


@router.post("/assessments/{assessment_id}/cancel")
async def cancel_assessment(
    assessment_id: uuid.UUID,
    request: Request,
    user: User = Depends(require_role("analyst")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    active_tools = (
        await db.execute(
            select(ToolExecution).where(ToolExecution.assessment_id == a.id, ToolExecution.status == "running")
        )
    ).scalars().all()
    killed = 0
    for te in active_tools:
        if cancel_active_process(str(te.id)):
            killed += 1
        te.status = "cancelled"
        te.completed_at = datetime.now(UTC)
    a.status = "cancelled"
    await record_audit(
        db, action="assessment.cancelled", resource_type="assessment", resource_id=str(a.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"killed_processes": killed},
    )
    await db.commit()
    await ws_hub.broadcast(str(a.id), "assessment_cancelled", {"killed_processes": killed})
    return {"ok": True, "status": a.status, "killed_processes": killed}


@router.get("/assessments/{assessment_id}/compare/{other_id}")
async def compare_assessments(
    assessment_id: uuid.UUID,
    other_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    a1 = await _get_org_assessment(db, assessment_id, user.organization_id)
    a2 = await _get_org_assessment(db, other_id, user.organization_id)
    f1 = {
        f.fingerprint: f
        for f in (
            await db.execute(
                select(Finding).where(Finding.assessment_id == a1.id, Finding.deleted_at.is_(None))
            )
        ).scalars().all()
    }
    f2 = {
        f.fingerprint: f
        for f in (
            await db.execute(
                select(Finding).where(Finding.assessment_id == a2.id, Finding.deleted_at.is_(None))
            )
        ).scalars().all()
    }
    new_keys = set(f2.keys()) - set(f1.keys())
    resolved_keys = set(f1.keys()) - set(f2.keys())
    persistent_keys = set(f1.keys()) & set(f2.keys())
    return {
        "baseline_id": str(a1.id),
        "comparison_id": str(a2.id),
        "new_findings": [{"title": f2[k].title, "severity": f2[k].severity} for k in new_keys],
        "resolved_findings": [{"title": f1[k].title, "severity": f1[k].severity} for k in resolved_keys],
        "persistent_count": len(persistent_keys),
    }


@router.delete("/assessments/{assessment_id}")
async def delete_assessment(
    assessment_id: uuid.UUID,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    a = await _get_org_assessment(db, assessment_id, user.organization_id)
    a.deleted_at = datetime.now(UTC)
    await db.commit()
    return {"ok": True}
