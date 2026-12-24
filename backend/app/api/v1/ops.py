import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import desc, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import client_ip, get_current_user, require_role
from app.core.config import get_settings
from app.core.crypto import decrypt_json, encrypt_json
from app.core.database import get_db
from app.integrations.cisa_kev import CISAKEVClient
from app.integrations.cwe_catalog import search_cwe
from app.integrations.llm import LLMClient, resolve_llm_config
from app.integrations.nvd import NVDClient
from app.models.assessment import Assessment
from app.models.attack_surface import Asset
from app.models.collab import AuditLog, Notification
from app.models.findings import Finding, Vulnerability
from app.models.identity import Integration, User
from app.schemas.common import IntegrationUpdateRequest, MemberRoleUpdate
from app.security.audit import record_audit

router = APIRouter(tags=["operations"])

_PROVIDER_CATALOG = [
    ("openai", "OpenAI API"),
    ("anthropic", "Anthropic Claude API"),
    ("openai_compatible", "OpenAI-Compatible Endpoint (Ollama / vLLM)"),
    ("nvd", "NIST NVD CVE API 2.0"),
    ("cisa_kev", "CISA Known Exploited Vulnerabilities"),
    ("s3", "S3-Compatible Artifact Storage"),
]


@router.get("/dashboard/summary")
async def dashboard_summary(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org = user.organization_id
    total_a = int(await db.scalar(select(func.count(Assessment.id)).where(Assessment.organization_id == org, Assessment.deleted_at.is_(None))) or 0)
    active_a = int(await db.scalar(select(func.count(Assessment.id)).where(Assessment.organization_id == org, Assessment.deleted_at.is_(None), Assessment.status.in_(["running", "awaiting_approval"]))) or 0)
    completed_a = int(await db.scalar(select(func.count(Assessment.id)).where(Assessment.organization_id == org, Assessment.deleted_at.is_(None), Assessment.status == "completed")) or 0)
    total_assets = int(await db.scalar(select(func.count(Asset.id)).where(Asset.organization_id == org)) or 0)

    sev_rows = (
        await db.execute(
            select(Finding.severity, func.count(Finding.id))
            .where(Finding.organization_id == org, Finding.deleted_at.is_(None))
            .group_by(Finding.severity)
        )
    ).all()
    sev = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    for s_name, cnt in sev_rows:
        if s_name in sev:
            sev[s_name] = int(cnt)

    recent_assessments = (
        await db.execute(
            select(Assessment)
            .where(Assessment.organization_id == org, Assessment.deleted_at.is_(None))
            .order_by(desc(Assessment.created_at))
            .limit(6)
        )
    ).scalars().all()
    recent_logs = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.organization_id == org)
            .order_by(desc(AuditLog.created_at))
            .limit(10)
        )
    ).scalars().all()

    return {
        "total_assessments": total_a,
        "active_assessments": active_a,
        "completed_assessments": completed_a,
        "total_assets": total_assets,
        "vulnerabilities": sev,
        "total_vulnerabilities": sum(sev.values()),
        "recent_assessments": [
            {
                "id": str(a.id), "name": a.name, "primary_target": a.primary_target,
                "stage": a.stage, "status": a.status, "intensity": a.intensity,
                "created_at": a.created_at,
            }
            for a in recent_assessments
        ],
        "recent_activities": [
            {
                "id": str(lg.id), "action": lg.action, "resource_type": lg.resource_type,
                "status": lg.status, "created_at": lg.created_at,
            }
            for lg in recent_logs
        ],
    }


@router.get("/knowledge/cwe")
async def knowledge_cwe(q: str = "", user: User = Depends(get_current_user)):
    return search_cwe(q)


@router.get("/knowledge/cve/{cve_id}")
async def knowledge_cve(cve_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = (await db.execute(select(Vulnerability).where(Vulnerability.cve_id == cve_id.upper()))).scalar_one_or_none()
    if row:
        return {
            "source": "local_cache",
            "cve_id": row.cve_id,
            "title": row.title,
            "description": row.description,
            "cvss_score": row.cvss_score,
            "severity": row.severity,
            "in_cisa_kev": row.in_cisa_kev,
            "references": json.loads(row.references_json or "[]"),
        }
    res = await NVDClient().lookup_cve(cve_id)
    if not res.get("ok"):
        raise HTTPException(status_code=502, detail=res.get("error", "NVD lookup failed."))
    return {"source": "nvd_live", **res["item"]}


@router.post("/knowledge/sync-kev")
async def sync_cisa_kev(user: User = Depends(require_role("analyst")), db: AsyncSession = Depends(get_db)):
    res = await CISAKEVClient().fetch_catalog(limit=150)
    if not res.get("ok"):
        return {"ok": False, "error": res.get("error"), "synced": 0}
    synced = 0
    for item in res["items"]:
        cid = item["cve_id"].upper()
        if not cid:
            continue
        existing = (await db.execute(select(Vulnerability).where(Vulnerability.cve_id == cid))).scalar_one_or_none()
        if existing is None:
            db.add(
                Vulnerability(
                    cve_id=cid,
                    title=item["title"][:300],
                    description=item["description"],
                    severity="high",
                    in_cisa_kev=True,
                    source="cisa_kev",
                )
            )
            synced += 1
        elif not existing.in_cisa_kev:
            existing.in_cisa_kev = True
            synced += 1
    await db.commit()
    return {"ok": True, "catalog_version": res.get("catalog_version"), "synced": synced, "total_in_feed": res.get("total_in_feed")}


@router.get("/integrations")
async def list_integrations(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = {
        r.provider: r
        for r in (
            await db.execute(select(Integration).where(Integration.organization_id == user.organization_id))
        ).scalars().all()
    }
    settings = get_settings()
    out = []
    for prov, label in _PROVIDER_CATALOG:
        row = rows.get(prov)
        has_secret = False
        if row and row.encrypted_config:
            has_secret = True
        env_configured = (
            (prov == "openai" and bool(settings.OPENAI_API_KEY))
            or (prov == "anthropic" and bool(settings.ANTHROPIC_API_KEY))
            or (prov == "nvd" and bool(settings.NVD_API_KEY))
            or (prov == "cisa_kev")
        )
        out.append(
            {
                "provider": prov,
                "display_name": label,
                "enabled": row.enabled if row else env_configured,
                "status": row.status if row else ("configured_via_env" if env_configured else "unconfigured"),
                "has_secret": has_secret or env_configured,
                "public_settings": json.loads(row.public_settings_json or "{}") if row else {},
                "last_checked_at": row.last_checked_at if row else None,
                "last_error": row.last_error if row else None,
            }
        )
    return out


@router.put("/integrations/{provider}")
async def upsert_integration(
    provider: str,
    body: IntegrationUpdateRequest,
    request: Request,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    catalog = dict(_PROVIDER_CATALOG)
    if provider not in catalog:
        raise HTTPException(status_code=404, detail="Unsupported integration provider.")
    row = (
        await db.execute(
            select(Integration).where(
                Integration.organization_id == user.organization_id,
                Integration.provider == provider,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = Integration(
            organization_id=user.organization_id,
            provider=provider,
            display_name=catalog[provider],
        )
        db.add(row)
    row.enabled = body.enabled
    row.public_settings_json = json.dumps(body.public_settings)
    if body.secrets:
        existing_secrets = decrypt_json(row.encrypted_config) if row.encrypted_config else {}
        existing_secrets.update({k: v for k, v in body.secrets.items() if v})
        row.encrypted_config = encrypt_json(existing_secrets)
    row.status = "configured" if (row.enabled and (row.encrypted_config or body.public_settings.get("base_url"))) else "unconfigured"
    await record_audit(
        db, action="integration.updated", resource_type="integration", resource_id=provider,
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
        details={"enabled": body.enabled, "secrets_updated": list(body.secrets.keys())},
    )
    await db.commit()
    return {"ok": True, "provider": provider, "status": row.status}


@router.post("/integrations/{provider}/test")
async def test_integration(
    provider: str,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    if provider in ("openai", "anthropic", "openai_compatible"):
        rows = list((await db.execute(select(Integration).where(Integration.organization_id == user.organization_id))).scalars().all())
        llm = LLMClient(resolve_llm_config(rows))
        if not llm.configured:
            return {"ok": False, "detail": "Provider is not configured with an API key or base URL."}
        return {"ok": True, "detail": f"Ready: {llm.config.provider} ({llm.config.model})", "status": llm.status_dict()}
    if provider == "cisa_kev":
        res = await CISAKEVClient().fetch_catalog(limit=1)
        return {"ok": res["ok"], "detail": res.get("error") or f"Reachable (feed v{res.get('catalog_version')})"}
    if provider == "nvd":
        res = await NVDClient().lookup_cve("CVE-2021-44228")
        return {"ok": res["ok"], "detail": res.get("error") or "NVD API reachable."}
    return {"ok": True, "detail": "Configuration saved; runtime storage test skipped."}


@router.get("/notifications")
async def list_notifications(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.organization_id == user.organization_id)
            .order_by(desc(Notification.created_at))
            .limit(30)
        )
    ).scalars().all()
    return [
        {
            "id": str(n.id), "level": n.level, "title": n.title,
            "message": n.message, "link": n.link, "is_read": n.is_read, "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    n = (
        await db.execute(
            select(Notification).where(Notification.id == notif_id, Notification.organization_id == user.organization_id)
        )
    ).scalar_one_or_none()
    if n is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    await db.commit()
    return {"ok": True}


@router.get("/audit-logs")
async def list_audit_logs(
    limit: int = 100,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.organization_id == user.organization_id)
            .order_by(desc(AuditLog.created_at))
            .limit(min(limit, 500))
        )
    ).scalars().all()
    return [
        {
            "id": str(lg.id), "action": lg.action, "resource_type": lg.resource_type,
            "resource_id": lg.resource_id, "status": lg.status, "ip_address": lg.ip_address,
            "details": json.loads(lg.details_json or "{}"), "created_at": lg.created_at,
        }
        for lg in rows
    ]


@router.get("/org/members")
async def list_members(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(User).where(User.organization_id == user.organization_id, User.deleted_at.is_(None))
        )
    ).scalars().all()
    return [
        {
            "id": str(u.id), "email": u.email, "full_name": u.full_name,
            "role": u.role, "mfa_enabled": u.mfa_enabled, "is_active": u.is_active, "created_at": u.created_at,
        }
        for u in rows
    ]


@router.patch("/org/members/{member_id}")
async def update_member_role(
    member_id: uuid.UUID,
    body: MemberRoleUpdate,
    user: User = Depends(require_role("owner")),
    db: AsyncSession = Depends(get_db),
):
    target = (
        await db.execute(
            select(User).where(User.id == member_id, User.organization_id == user.organization_id)
        )
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot change your own owner role.")
    target.role = body.role
    await db.commit()
    return {"ok": True, "id": str(target.id), "role": target.role}


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    db_ok = True
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    settings = get_settings()
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": "HackerGPT",
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "error",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/health/metrics")
async def metrics(db: AsyncSession = Depends(get_db)):
    from fastapi.responses import PlainTextResponse

    a_cnt = int(await db.scalar(select(func.count(Assessment.id))) or 0)
    f_cnt = int(await db.scalar(select(func.count(Finding.id))) or 0)
    lines = [
        "# HELP hackergpt_assessments_total Total assessments in database",
        "# TYPE hackergpt_assessments_total gauge",
        f"hackergpt_assessments_total {a_cnt}",
        "# HELP hackergpt_findings_total Total findings in database",
        "# TYPE hackergpt_findings_total gauge",
        f"hackergpt_findings_total {f_cnt}",
    ]
    return PlainTextResponse("\n".join(lines) + "\n")
