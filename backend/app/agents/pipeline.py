"""Six specialized HackerGPT agents executing real, scope-enforced assessments."""

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.cvss import calculate_cvss31
from app.integrations.cwe_catalog import get_cwe
from app.integrations.llm import LLMClient, resolve_llm_config
from app.models.assessment import Assessment, AssessmentScope, AuthorizedTarget
from app.models.attack_surface import Asset, IPAddress, Service, Subdomain, Technology
from app.models.collab import ApprovalRequest, Notification
from app.models.execution import AgentExecution, ToolExecution
from app.models.findings import Evidence, Finding, Vulnerability
from app.models.identity import Integration
from app.orchestrator.ws_hub import ws_hub
from app.reporting.generator import generate_report_bytes
from app.security.prompt_guard import wrap_untrusted_content
from app.security.scope_validator import ScopeContext, ScopeRule, ScopeValidator, extract_host
from app.tools.executor import tool_executor
from app.tools.registry import tool_registry

_RISKY_PORTS: dict[int, tuple[str, str, float, str]] = {
    21: ("FTP Service Exposed", "high", 7.5, "CWE-311"),
    23: ("Telnet Service Exposed (Cleartext)", "high", 7.5, "CWE-311"),
    445: ("SMB Service Exposed", "high", 7.5, "CWE-284"),
    1433: ("Microsoft SQL Server Exposed", "high", 7.5, "CWE-284"),
    3306: ("MySQL Database Port Exposed", "high", 7.5, "CWE-284"),
    3389: ("RDP Remote Desktop Exposed", "high", 7.5, "CWE-284"),
    5432: ("PostgreSQL Database Port Exposed", "high", 7.5, "CWE-284"),
    6379: ("Redis Service Port Exposed", "critical", 9.0, "CWE-284"),
    27017: ("MongoDB Database Port Exposed", "high", 8.2, "CWE-284"),
}


async def load_scope_context(db: AsyncSession, assessment: Assessment) -> ScopeContext:
    scope_res = await db.execute(
        select(AssessmentScope).where(AssessmentScope.assessment_id == assessment.id)
    )
    scope = scope_res.scalar_one_or_none()
    rules: list[ScopeRule] = []
    exclusions: list[str] = []
    allowed_ports: list[int] = []
    allow_local = False
    allow_active = False
    max_rpm = 30
    if scope is not None:
        t_res = await db.execute(
            select(AuthorizedTarget).where(AuthorizedTarget.scope_id == scope.id)
        )
        rules = [ScopeRule(t.target_type, t.value) for t in t_res.scalars().all()]
        exclusions = json.loads(scope.exclusions_json or "[]")
        allowed_ports = json.loads(scope.allowed_ports_json or "[]")
        allow_local = bool(scope.allow_local_targets)
        allow_active = bool(scope.allow_active_scanning)
        max_rpm = int(scope.max_requests_per_min or 30)
    return ScopeContext(
        authorization_confirmed=assessment.authorization_confirmed,
        authorization_statement=assessment.authorization_statement,
        targets=rules,
        exclusions=exclusions,
        allow_local_targets=allow_local,
        allow_active_scanning=allow_active,
        allowed_ports=allowed_ports,
        max_requests_per_min=max_rpm,
    )


def _finding_fp(assessment_id: uuid.UUID, title: str, asset: str, endpoint: str = "") -> str:
    raw = f"{assessment_id}|{title.strip().lower()}|{asset.strip().lower()}|{endpoint.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


async def _upsert_finding(
    db: AsyncSession,
    *,
    assessment: Assessment,
    asset_id: uuid.UUID | None,
    title: str,
    severity: str,
    cvss_score: float,
    cvss_vector: str,
    confidence: str,
    affected_asset: str,
    affected_endpoint: str,
    cwe_id: str | None,
    source_tool: str,
    description: str,
    impact: str,
    safe_reproduction: str,
    remediation: str,
    evidence_title: str = "",
    evidence_content: str = "",
    evidence_type: str = "http_header",
    tool_execution_id: uuid.UUID | None = None,
) -> Finding:
    fp = _finding_fp(assessment.id, title, affected_asset, affected_endpoint)
    existing = await db.execute(
        select(Finding).where(
            Finding.assessment_id == assessment.id,
            Finding.fingerprint == fp,
            Finding.deleted_at.is_(None),
        )
    )
    row = existing.scalar_one_or_none()
    if row is not None:
        return row
    finding = Finding(
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        asset_id=asset_id,
        fingerprint=fp,
        title=title,
        severity=severity,
        cvss_score=cvss_score,
        cvss_vector=cvss_vector,
        confidence=confidence,
        validation_status="potential",
        remediation_status="open",
        affected_asset=affected_asset,
        affected_endpoint=affected_endpoint,
        cwe_id=cwe_id,
        source_tool=source_tool,
        description=description,
        impact=impact,
        safe_reproduction=safe_reproduction,
        remediation=remediation,
        references_json=json.dumps(
            [f"https://cwe.mitre.org/data/definitions/{cwe_id.split('-')[1]}.html"] if cwe_id and "-" in cwe_id else []
        ),
    )
    db.add(finding)
    await db.flush()
    if evidence_content:
        db.add(
            Evidence(
                organization_id=assessment.organization_id,
                assessment_id=assessment.id,
                finding_id=finding.id,
                tool_execution_id=tool_execution_id,
                evidence_type=evidence_type,
                title=evidence_title or title,
                content=evidence_content[:4000],
                sha256=hashlib.sha256(evidence_content.encode("utf-8", errors="replace")).hexdigest(),
            )
        )
    return finding


async def _record_tool_exec(
    db: AsyncSession,
    *,
    assessment: Assessment,
    agent_exec_id: uuid.UUID | None,
    user_id: uuid.UUID | None,
    tool_id: str,
    target: str,
    scope_validator: ScopeValidator,
    parameters: dict[str, Any] | None = None,
    approved: bool = False,
) -> tuple[ToolExecution, Any]:
    exec_uuid = uuid.uuid4()
    te = ToolExecution(
        id=exec_uuid,
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        agent_execution_id=agent_exec_id,
        requested_by=user_id,
        tool_id=tool_id,
        target=target,
        status="running",
        risk_level=(tool_registry.get_spec(tool_id).risk_level if tool_registry.get_spec(tool_id) else "unknown"),
        parameters_json=json.dumps(parameters or {}),
        started_at=datetime.now(UTC),
    )
    db.add(te)
    await db.flush()
    await ws_hub.broadcast(
        str(assessment.id),
        "tool_started",
        {"execution_id": str(te.id), "tool_id": tool_id, "target": target},
    )

    result = await tool_executor.execute(
        execution_id=str(te.id),
        tool_id=tool_id,
        target=target,
        scope_validator=scope_validator,
        parameters=parameters or {},
        approved=approved,
        assessment_id=str(assessment.id),
    )

    te.status = result.status
    te.argv_preview = result.argv_preview
    te.stdout_preview = result.stdout[:4000]
    te.stderr_preview = result.stderr[:2000]
    te.parsed_output_json = json.dumps(result.parsed, default=str)[:16000]
    te.exit_code = result.exit_code
    te.duration_ms = result.duration_ms
    te.error_message = result.error_message or None
    art = result.parsed.get("_artifact") if isinstance(result.parsed, dict) else None
    if isinstance(art, dict):
        te.artifact_key = art.get("key")
    te.completed_at = datetime.now(UTC)
    await db.flush()

    await ws_hub.broadcast(
        str(assessment.id),
        "tool_completed",
        {"execution_id": str(te.id), "tool_id": tool_id, "status": te.status, "duration_ms": te.duration_ms},
    )
    return te, result


async def run_recon_agent(
    db: AsyncSession,
    assessment: Assessment,
    user_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Agent 1: Passive DNS, HTTP probe, tech fingerprinting, TLS metadata, optional passive subdomain tools."""
    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    target = assessment.primary_target
    host = extract_host(target)

    ae = AgentExecution(
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        agent_key="recon_agent",
        stage="reconnaissance",
        status="running",
        reasoning=f"Running passive reconnaissance on authorized target '{target}' (DNS, HTTP headers/tech, TLS).",
        input_json=json.dumps({"target": target}),
        started_at=datetime.now(UTC),
    )
    db.add(ae)
    await db.flush()

    asset_res = await db.execute(
        select(Asset).where(Asset.assessment_id == assessment.id, Asset.hostname == host)
    )
    asset = asset_res.scalar_one_or_none()
    if asset is None:
        asset = Asset(
            organization_id=assessment.organization_id,
            assessment_id=assessment.id,
            asset_type="web_app" if target.startswith(("http://", "https://")) else "domain",
            hostname=host,
            url=target if target.startswith(("http://", "https://")) else None,
            discovery_source="recon_agent",
        )
        db.add(asset)
        await db.flush()

    summary: dict[str, Any] = {"target": target, "tools": {}, "ips_found": 0, "technologies_found": 0, "subdomains_found": 0}

    # 1. DNS Recon
    te_dns, res_dns = await _record_tool_exec(
        db, assessment=assessment, agent_exec_id=ae.id, user_id=user_id,
        tool_id="dns_recon", target=host, scope_validator=validator,
    )
    summary["tools"]["dns_recon"] = {"status": res_dns.status, "error": res_dns.error_message}
    if res_dns.ok:
        for ip in res_dns.parsed.get("ip_addresses", []):
            exists = await db.execute(
                select(IPAddress).where(IPAddress.assessment_id == assessment.id, IPAddress.address == ip)
            )
            if exists.scalar_one_or_none() is None:
                db.add(
                    IPAddress(
                        organization_id=assessment.organization_id,
                        assessment_id=assessment.id,
                        asset_id=asset.id,
                        address=ip,
                        ip_version=6 if ":" in ip else 4,
                        hostname=host,
                        source="dns_recon",
                    )
                )
                summary["ips_found"] += 1

    # 2. HTTP Probe
    te_http, res_http = await _record_tool_exec(
        db, assessment=assessment, agent_exec_id=ae.id, user_id=user_id,
        tool_id="http_probe", target=target, scope_validator=validator,
    )
    summary["tools"]["http_probe"] = {"status": res_http.status, "error": res_http.error_message}
    if res_http.ok:
        asset.url = res_http.parsed.get("final_url") or asset.url
        asset.status_code = res_http.parsed.get("status_code")
        asset.title = res_http.parsed.get("title") or asset.title
        asset.asset_type = "web_app"
        asset.metadata_json = json.dumps(
            {
                "is_https": res_http.parsed.get("is_https"),
                "exposed_endpoints": res_http.parsed.get("exposed_endpoints", []),
                "disclosure_headers": res_http.parsed.get("disclosure_headers", {}),
            }
        )
        for tech in res_http.parsed.get("technologies", []):
            exists = await db.execute(
                select(Technology).where(
                    Technology.assessment_id == assessment.id,
                    Technology.name == tech["name"],
                )
            )
            if exists.scalar_one_or_none() is None:
                db.add(
                    Technology(
                        organization_id=assessment.organization_id,
                        assessment_id=assessment.id,
                        asset_id=asset.id,
                        name=tech["name"],
                        category=tech.get("category", "general"),
                        version=tech.get("version", ""),
                        confidence=int(tech.get("confidence", 80)),
                        evidence=tech.get("evidence", ""),
                    )
                )
                summary["technologies_found"] += 1

    # 3. TLS Inspection (port 443)
    te_tls, res_tls = await _record_tool_exec(
        db, assessment=assessment, agent_exec_id=ae.id, user_id=user_id,
        tool_id="tls_inspect", target=host, scope_validator=validator, parameters={"port": 443},
    )
    summary["tools"]["tls_inspect"] = {"status": res_tls.status, "error": res_tls.error_message}
    if res_tls.ok:
        sans = (res_tls.parsed.get("certificate") or {}).get("sans", [])
        for san in sans:
            if san.startswith("*.") or san.lower() == host:
                continue
            in_scope, _ = validator.validate_target(san, resolve_dns=False)
            if not in_scope:
                continue
            exists = await db.execute(
                select(Subdomain).where(Subdomain.assessment_id == assessment.id, Subdomain.hostname == san.lower())
            )
            if exists.scalar_one_or_none() is None:
                db.add(
                    Subdomain(
                        organization_id=assessment.organization_id,
                        assessment_id=assessment.id,
                        asset_id=asset.id,
                        hostname=san.lower(),
                        source="tls_san",
                        in_scope=True,
                    )
                )
                summary["subdomains_found"] += 1

    # 4. Generate web/DNS/TLS findings directly from actual observed passive tool results
    await _derive_passive_findings(db, assessment, asset, te_dns, res_dns, te_http, res_http, te_tls, res_tls)

    assessment.stage = "reconnaissance"
    assessment.status = "completed" if assessment.status != "paused" else "paused"
    ae.status = "completed"
    ae.output_json = json.dumps(summary)
    ae.completed_at = datetime.now(UTC)
    await db.commit()
    await ws_hub.broadcast(str(assessment.id), "stage_changed", {"stage": assessment.stage, "summary": summary})
    return summary


async def _derive_passive_findings(
    db: AsyncSession,
    assessment: Assessment,
    asset: Asset,
    te_dns: ToolExecution,
    res_dns: Any,
    te_http: ToolExecution,
    res_http: Any,
    te_tls: ToolExecution,
    res_tls: Any,
) -> None:
    host = asset.hostname

    if res_dns.ok:
        if not res_dns.parsed.get("has_spf") and res_dns.parsed.get("records", {}).get("MX"):
            s, sev, vec = calculate_cvss31(av="N", ac="H", pr="N", ui="R", s="U", c="N", i="L", a="N")
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Missing SPF Record on Mail-Enabled Domain",
                severity="low", cvss_score=s, cvss_vector=vec, confidence="firm",
                affected_asset=host, affected_endpoint=f"dns://{host}/TXT",
                cwe_id="CWE-345", source_tool="dns_recon",
                description="Domain advertises MX records but no v=spf1 TXT record was detected.",
                impact="Increases exposure to email sender spoofing and phishing impersonation.",
                safe_reproduction=f"Query TXT records for {host} and confirm absence of v=spf1.",
                remediation="Publish an explicit SPF TXT record authorizing legitimate mail senders.",
                evidence_title="DNS TXT Records",
                evidence_content=json.dumps(res_dns.parsed.get("records", {}).get("TXT", [])),
                evidence_type="dns_record", tool_execution_id=te_dns.id,
            )
        if not res_dns.parsed.get("has_dmarc") and res_dns.parsed.get("records", {}).get("MX"):
            s, sev, vec = calculate_cvss31(av="N", ac="H", pr="N", ui="R", s="U", c="N", i="L", a="N")
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Missing DMARC Policy Record",
                severity="low", cvss_score=s, cvss_vector=vec, confidence="firm",
                affected_asset=host, affected_endpoint=f"dns://_dmarc.{host}/TXT",
                cwe_id="CWE-345", source_tool="dns_recon",
                description="No v=DMARC1 record was found at _dmarc subdomain for a mail-enabled domain.",
                impact="Receiving mail servers lack domain-owner policy guidance for spoofed messages.",
                safe_reproduction=f"Query TXT records for _dmarc.{host}.",
                remediation="Publish a DMARC TXT record starting with monitoring (p=none) and moving to quarantine/reject.",
                evidence_title="DMARC Query Result",
                evidence_content=json.dumps(res_dns.parsed.get("dmarc_records", [])),
                evidence_type="dns_record", tool_execution_id=te_dns.id,
            )

    if res_http.ok:
        url = res_http.parsed.get("final_url", host)
        sh = res_http.parsed.get("security_headers") or {}
        header_checks = [
            ("strict-transport-security", "Missing Strict-Transport-Security (HSTS) Header", "low", "CWE-311",
             "HTTPS response does not enforce HSTS.", "Clients may initially connect over unencrypted HTTP.",
             "Add Strict-Transport-Security: max-age=31536000; includeSubDomains."),
            ("content-security-policy", "Missing Content-Security-Policy (CSP) Header", "medium", "CWE-693",
             "Response lacks a Content-Security-Policy header.", "Weakens defense-in-depth against client-side script injection.",
             "Deploy a tailored CSP restricting script-src, object-src, and frame-ancestors."),
            ("x-frame-options", "Missing X-Frame-Options Header", "low", "CWE-1021",
             "Response does not declare X-Frame-Options.", "Pages may be embeddable in third-party iframes (clickjacking risk).",
             "Set X-Frame-Options: DENY (or SAMEORIGIN) and CSP frame-ancestors."),
            ("x-content-type-options", "Missing X-Content-Type-Options Header", "low", "CWE-693",
             "Response lacks X-Content-Type-Options: nosniff.", "Browsers may MIME-sniff responses unpredictably.",
             "Add X-Content-Type-Options: nosniff to all HTTP responses."),
            ("referrer-policy", "Missing Referrer-Policy Header", "informational", "CWE-200",
             "Response lacks Referrer-Policy.", "Sensitive URL paths may leak via Referer headers to third parties.",
             "Set Referrer-Policy: strict-origin-when-cross-origin."),
        ]
        for hdr, title, sev, cwe, desc, imp, rem in header_checks:
            if hdr == "strict-transport-security" and not res_http.parsed.get("is_https"):
                continue
            if not sh.get(hdr):
                cvss_val = 4.3 if sev == "medium" else (3.1 if sev == "low" else 0.0)
                await _upsert_finding(
                    db, assessment=assessment, asset_id=asset.id,
                    title=title, severity=sev, cvss_score=cvss_val,
                    cvss_vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:N/I:L/A:N" if cvss_val else "",
                    confidence="firm", affected_asset=host, affected_endpoint=url,
                    cwe_id=cwe, source_tool="http_probe", description=desc, impact=imp,
                    safe_reproduction=f"Send a standard GET request to {url} and inspect response headers for '{hdr}'.",
                    remediation=rem,
                    evidence_title=f"Observed Security Headers ({url})",
                    evidence_content=json.dumps(sh, indent=2),
                    evidence_type="http_header", tool_execution_id=te_http.id,
                )

        acao = (sh.get("access-control-allow-origin") or "").strip()
        acac = (sh.get("access-control-allow-credentials") or "").strip().lower()
        if acao == "*" and acac == "true":
            s, _, vec = calculate_cvss31(av="N", ac="L", pr="N", ui="R", s="U", c="H", i="L", a="N")
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Permissive Wildcard CORS With Credentials",
                severity="high", cvss_score=s, cvss_vector=vec, confidence="firm",
                affected_asset=host, affected_endpoint=url, cwe_id="CWE-942",
                source_tool="http_probe",
                description="Response sets Access-Control-Allow-Origin: * alongside Access-Control-Allow-Credentials: true.",
                impact="Overly broad cross-origin trust configuration.",
                safe_reproduction=f"Inspect CORS headers returned by GET {url}.",
                remediation="Specify explicit trusted origins instead of wildcard '*' when credentials are allowed.",
                evidence_title="CORS Headers",
                evidence_content=f"Access-Control-Allow-Origin: {acao}\nAccess-Control-Allow-Credentials: {acac}",
                evidence_type="http_header", tool_execution_id=te_http.id,
            )

        disc = res_http.parsed.get("disclosure_headers") or {}
        if disc:
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Server / Technology Version Disclosure Headers",
                severity="informational", cvss_score=0.0, cvss_vector="",
                confidence="firm", affected_asset=host, affected_endpoint=url,
                cwe_id="CWE-200", source_tool="http_probe",
                description="Response includes headers exposing backend server or framework identifiers.",
                impact="Assists reconnaissance and version targeting.",
                safe_reproduction=f"Inspect response headers on GET {url}.",
                remediation="Disable or strip Server, X-Powered-By, and framework version banners.",
                evidence_title="Disclosure Headers",
                evidence_content=json.dumps(disc, indent=2),
                evidence_type="http_header", tool_execution_id=te_http.id,
            )

        for ck in res_http.parsed.get("cookie_issues", []):
            missing = ck.get("missing_flags", [])
            if not missing:
                continue
            cwe = "CWE-614" if "secure" in missing else ("CWE-1004" if "httponly" in missing else "CWE-352")
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title=f"Cookie '{ck['name']}' Missing Security Attributes ({', '.join(missing)})",
                severity="low", cvss_score=3.1, cvss_vector="CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:N/A:N",
                confidence="firm", affected_asset=host, affected_endpoint=url,
                cwe_id=cwe, source_tool="http_probe",
                description=f"Set-Cookie header for '{ck['name']}' omits: {', '.join(missing)}.",
                impact="Increases risk of cookie interception, client-side script access, or cross-site transmission.",
                safe_reproduction=f"Inspect Set-Cookie header returned by GET {url}.",
                remediation="Apply Secure, HttpOnly, and SameSite=Lax/Strict flags as appropriate.",
                evidence_title=f"Cookie Attribute Check ({ck['name']})",
                evidence_content=json.dumps(ck),
                evidence_type="cookie", tool_execution_id=te_http.id,
            )

        for ep in res_http.parsed.get("exposed_endpoints", []):
            if ep["path"] in ("/openapi.json", "/swagger.json"):
                await _upsert_finding(
                    db, assessment=assessment, asset_id=asset.id,
                    title=f"Publicly Accessible API Schema ({ep['path']})",
                    severity="low", cvss_score=2.6, cvss_vector="",
                    confidence="firm", affected_asset=host, affected_endpoint=ep["url"],
                    cwe_id="CWE-200", source_tool="http_probe",
                    description=f"API specification endpoint {ep['path']} responded HTTP 200 ({ep['size']} bytes).",
                    impact="Exposes full API route and parameter inventory to unauthenticated users.",
                    safe_reproduction=f"Send GET {ep['url']} and verify HTTP 200 response.",
                    remediation="Restrict OpenAPI/Swagger documentation endpoints to authenticated or internal networks in production.",
                    evidence_title=f"Exposed Schema ({ep['path']})",
                    evidence_content=json.dumps(ep),
                    evidence_type="http_response", tool_execution_id=te_http.id,
                )

    if res_tls.ok:
        tls_ver = res_tls.parsed.get("tls_version", "")
        cert = res_tls.parsed.get("certificate") or {}
        if tls_ver in ("TLSv1", "TLSv1.1", "SSLv3"):
            s, _, vec = calculate_cvss31(av="N", ac="H", pr="N", ui="N", s="U", c="H", i="N", a="N")
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title=f"Deprecated TLS Protocol Negotiated ({tls_ver})",
                severity="medium", cvss_score=s, cvss_vector=vec, confidence="firm",
                affected_asset=host, affected_endpoint=f"tls://{host}:443",
                cwe_id="CWE-326", source_tool="tls_inspect",
                description=f"Server negotiated deprecated protocol version {tls_ver}.",
                impact="Exposes connections to legacy protocol downgrade and cryptographic weaknesses.",
                safe_reproduction=f"Establish a standard TLS handshake with {host}:443 and inspect negotiated protocol version.",
                remediation="Disable SSLv3, TLS 1.0, and TLS 1.1; enforce TLS 1.2 and TLS 1.3.",
                evidence_title="TLS Handshake Result",
                evidence_content=json.dumps(res_tls.parsed, indent=2),
                evidence_type="tls", tool_execution_id=te_tls.id,
            )
        if cert.get("expired"):
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Expired TLS Certificate",
                severity="high", cvss_score=7.4, cvss_vector="CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N",
                confidence="firm", affected_asset=host, affected_endpoint=f"tls://{host}:443",
                cwe_id="CWE-295", source_tool="tls_inspect",
                description=f"Certificate expired on {cert.get('not_after')}.",
                impact="Clients cannot trust server identity and legitimate traffic will fail or bypass validation.",
                safe_reproduction=f"Inspect certificate validity dates on {host}:443.",
                remediation="Renew and redeploy a valid CA-signed TLS certificate immediately.",
                evidence_title="Certificate Metadata",
                evidence_content=json.dumps(cert, indent=2),
                evidence_type="tls", tool_execution_id=te_tls.id,
            )
        elif cert.get("self_signed"):
            await _upsert_finding(
                db, assessment=assessment, asset_id=asset.id,
                title="Self-Signed TLS Certificate Detected",
                severity="medium", cvss_score=5.9, cvss_vector="CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N",
                confidence="firm", affected_asset=host, affected_endpoint=f"tls://{host}:443",
                cwe_id="CWE-295", source_tool="tls_inspect",
                description="TLS certificate subject matches issuer (self-signed).",
                impact="Browsers and API clients cannot verify certificate chain authenticity.",
                safe_reproduction=f"Inspect certificate subject/issuer on {host}:443.",
                remediation="Replace with a certificate issued by a trusted Certificate Authority.",
                evidence_title="Certificate Metadata",
                evidence_content=json.dumps(cert, indent=2),
                evidence_type="tls", tool_execution_id=te_tls.id,
            )


async def run_web_assessment_agent(
    db: AsyncSession,
    assessment: Assessment,
    approved: bool,
    user_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Agent 2: Executes approved active web scanners (nikto / nuclei / testssl) when installed."""
    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    host = extract_host(assessment.primary_target)
    ae = AgentExecution(
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        agent_key="web_agent",
        stage="security_testing",
        status="running",
        reasoning="Executing approved non-destructive web configuration scanners available in this environment.",
        started_at=datetime.now(UTC),
    )
    db.add(ae)
    await db.flush()

    asset_res = await db.execute(
        select(Asset).where(Asset.assessment_id == assessment.id, Asset.hostname == host)
    )
    asset = asset_res.scalar_one_or_none()
    out: dict[str, Any] = {"tools": {}, "findings_added": 0}

    for tid in ("nikto", "nuclei", "testssl"):
        avail = tool_registry.probe_tool(tid)
        if not avail.installed:
            out["tools"][tid] = {"status": "unavailable", "detail": avail.status_detail}
            continue
        spec = tool_registry.get_spec(tid)
        te, res = await _record_tool_exec(
            db, assessment=assessment, agent_exec_id=ae.id, user_id=user_id,
            tool_id=tid, target=assessment.primary_target, scope_validator=validator,
            approved=approved if (spec and spec.requires_approval) else True,
        )
        out["tools"][tid] = {"status": res.status, "error": res.error_message}
        if res.ok and tid in ("nikto", "nuclei"):
            for item in res.parsed.get("findings", [])[:25]:
                title = (item.get("name") or item.get("msg") or "Web config finding")[:280]
                sev = str(item.get("severity", "informational")).lower()
                if sev not in ("critical", "high", "medium", "low", "informational"):
                    sev = "informational"
                await _upsert_finding(
                    db, assessment=assessment, asset_id=asset.id if asset else None,
                    title=title, severity=sev, cvss_score=0.0, cvss_vector="",
                    confidence="tentative", affected_asset=host,
                    affected_endpoint=str(item.get("matched_at") or item.get("url") or assessment.primary_target),
                    cwe_id="CWE-16", source_tool=tid,
                    description=str(item.get("description") or item.get("msg") or ""),
                    impact="Requires review and safe validation to confirm real-world impact.",
                    safe_reproduction=f"Review raw {tid} execution artifact {te.id} and manually inspect the endpoint.",
                    remediation="Apply hardening guidance corresponding to the reported server/app misconfiguration.",
                    evidence_title=f"{tid} Finding",
                    evidence_content=json.dumps(item),
                    evidence_type="scanner_output", tool_execution_id=te.id,
                )
                out["findings_added"] += 1

    ae.status = "completed"
    ae.output_json = json.dumps(out)
    ae.completed_at = datetime.now(UTC)
    await db.commit()
    return out


async def run_network_assessment_agent(
    db: AsyncSession,
    assessment: Assessment,
    approved: bool,
    user_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Agent 3: Runs approved Nmap TCP service/version discovery and maps exposed services."""
    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    host = extract_host(assessment.primary_target)
    ae = AgentExecution(
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        agent_key="network_agent",
        stage="security_testing",
        status="running",
        reasoning="Executing approved conservative Nmap TCP connect service discovery (-sT -Pn -T3 --version-light).",
        started_at=datetime.now(UTC),
    )
    db.add(ae)
    await db.flush()

    asset_res = await db.execute(
        select(Asset).where(Asset.assessment_id == assessment.id, Asset.hostname == host)
    )
    asset = asset_res.scalar_one_or_none()
    te, res = await _record_tool_exec(
        db, assessment=assessment, agent_exec_id=ae.id, user_id=user_id,
        tool_id="nmap", target=host, scope_validator=validator,
        parameters={"top_ports": 100, "service_version": True}, approved=approved,
    )
    services_saved = 0
    if res.ok:
        for svc in res.parsed.get("services", []):
            exists = await db.execute(
                select(Service).where(
                    Service.assessment_id == assessment.id,
                    Service.ip_address == (svc["ip_address"] or host),
                    Service.port == svc["port"],
                    Service.protocol == svc["protocol"],
                )
            )
            if exists.scalar_one_or_none() is None:
                db.add(
                    Service(
                        organization_id=assessment.organization_id,
                        assessment_id=assessment.id,
                        asset_id=asset.id if asset else None,
                        ip_address=svc["ip_address"] or host,
                        port=svc["port"],
                        protocol=svc["protocol"],
                        state=svc["state"],
                        service_name=svc["service_name"],
                        product=svc["product"],
                        version=svc["version"],
                        banner=svc["banner"],
                        source_tool="nmap",
                    )
                )
                services_saved += 1
            if svc["port"] in _RISKY_PORTS:
                title, sev, cvss, cwe = _RISKY_PORTS[svc["port"]]
                await _upsert_finding(
                    db, assessment=assessment, asset_id=asset.id if asset else None,
                    title=f"{title} (Port {svc['port']}/{svc['protocol']})",
                    severity=sev, cvss_score=cvss,
                    cvss_vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
                    confidence="firm", affected_asset=host,
                    affected_endpoint=f"{svc['protocol']}://{svc['ip_address'] or host}:{svc['port']}",
                    cwe_id=cwe, source_tool="nmap",
                    description=f"Open network service detected: {svc['service_name']} {svc['banner']}".strip(),
                    impact="Exposes administrative, database, or cleartext service to the assessed network scope.",
                    safe_reproduction=f"Verify port {svc['port']}/{svc['protocol']} reachability on {host} from an authorized host.",
                    remediation="Restrict access via firewall/security groups, disable cleartext services, or place behind a VPN.",
                    evidence_title="Nmap Service Record",
                    evidence_content=json.dumps(svc),
                    evidence_type="network_service", tool_execution_id=te.id,
                )

    out = {"status": res.status, "error": res.error_message, "services_saved": services_saved}
    ae.status = "completed" if res.ok else ("blocked" if res.status == "blocked" else "failed")
    ae.output_json = json.dumps(out)
    ae.error_message = res.error_message or None
    ae.completed_at = datetime.now(UTC)
    await db.commit()
    return out


async def run_intel_agent(db: AsyncSession, assessment: Assessment) -> dict[str, Any]:
    """Agent 4: Correlates findings, enriches CWE metadata, checks cached KEV CVEs, optional LLM synthesis."""
    ae = AgentExecution(
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        agent_key="intel_agent",
        stage="ai_analysis",
        status="running",
        reasoning="Normalizing findings, enriching CWE/KEV references, calculating severity counts, and checking duplicates.",
        started_at=datetime.now(UTC),
    )
    db.add(ae)
    await db.flush()

    f_res = await db.execute(
        select(Finding).where(Finding.assessment_id == assessment.id, Finding.deleted_at.is_(None))
    )
    findings = f_res.scalars().all()

    kev_res = await db.execute(select(Vulnerability).where(Vulnerability.in_cisa_kev.is_(True)))
    kev_cves = {v.cve_id for v in kev_res.scalars().all() if v.cve_id}

    enriched = 0
    for f in findings:
        cwe = get_cwe(f.cwe_id)
        if cwe and not f.remediation:
            f.remediation = cwe["remediation"]
            enriched += 1
        if f.cve_id and f.cve_id.upper() in kev_cves:
            f.in_cisa_kev = True
            enriched += 1

    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "informational": 0}
    for f in findings:
        counts[f.severity if f.severity in counts else "informational"] += 1

    # Check LLM availability honestly
    int_res = await db.execute(select(Integration).where(Integration.organization_id == assessment.organization_id))
    llm = LLMClient(resolve_llm_config(list(int_res.scalars().all())))

    analysis_mode = "local_deterministic"
    narrative = (
        f"[Local Deterministic Engine — No LLM Configured] Correlated {len(findings)} finding(s) for "
        f"{assessment.primary_target}: {counts['critical']} critical, {counts['high']} high, "
        f"{counts['medium']} medium, {counts['low']} low, {counts['informational']} informational. "
        "Prioritize fixing exposed sensitive services, expired TLS, permissive CORS, and missing CSP/HSTS headers. "
        "Note: scanner-reported items remain 'potential' until validated."
    )
    if llm.configured:
        findings_digest = "\n".join(
            f"- [{f.severity}] {f.title} ({f.cwe_id or 'N/A'}) @ {f.affected_endpoint}"
            for f in findings[:40]
        )
        resp = await llm.complete(
            [
                {
                    "role": "user",
                    "content": (
                        "Summarize the risk posture and recommended remediation order for these authorized assessment findings.\n"
                        + wrap_untrusted_content("assessment_findings", findings_digest)
                    ),
                }
            ]
        )
        if resp.get("ok"):
            analysis_mode = f"llm:{resp['provider']}:{resp['model']}"
            narrative = resp["content"]

    analysis = {
        "mode": analysis_mode,
        "llm_configured": llm.configured,
        "total_findings": len(findings),
        "enriched": enriched,
        "severity_counts": counts,
        "narrative": narrative,
        "analyzed_at": datetime.now(UTC).isoformat(),
    }
    assessment.analysis_summary_json = json.dumps(analysis)
    assessment.stage = "ai_analysis"
    ae.status = "completed"
    ae.output_json = json.dumps(analysis)
    ae.completed_at = datetime.now(UTC)
    await db.commit()
    await ws_hub.broadcast(str(assessment.id), "stage_changed", {"stage": assessment.stage, "analysis": analysis})
    return analysis


async def run_validation_agent(
    db: AsyncSession,
    assessment: Assessment,
    finding_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Agent 5: Safe, non-destructive verification against live headers/TLS only; never sends payloads."""
    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    host = extract_host(assessment.primary_target)

    q = select(Finding).where(Finding.assessment_id == assessment.id, Finding.deleted_at.is_(None))
    if finding_id is not None:
        q = q.where(Finding.id == finding_id)
    findings = list((await db.execute(q)).scalars().all())

    confirmed = 0
    manual_review = 0
    false_pos = 0

    # Re-fetch fresh HTTP & TLS posture once (non-destructive)
    http_res = (
        await tool_executor.execute(
            execution_id=str(uuid.uuid4()),
            tool_id="http_probe",
            target=assessment.primary_target,
            scope_validator=validator,
            parameters={"check_metadata_paths": False},
            approved=True,
            assessment_id=str(assessment.id),
        )
        if any(f.source_tool == "http_probe" for f in findings)
        else None
    )

    tls_res = (
        await tool_executor.execute(
            execution_id=str(uuid.uuid4()),
            tool_id="tls_inspect",
            target=host,
            scope_validator=validator,
            parameters={"port": 443},
            approved=True,
            assessment_id=str(assessment.id),
        )
        if any(f.source_tool == "tls_inspect" for f in findings)
        else None
    )

    for f in findings:
        now = datetime.now(UTC)
        if f.source_tool == "http_probe" and http_res and http_res.ok:
            sh = http_res.parsed.get("security_headers") or {}
            title_l = f.title.lower()
            hdr_map = {
                "strict-transport-security": "strict-transport-security",
                "content-security-policy": "content-security-policy",
                "x-frame-options": "x-frame-options",
                "x-content-type-options": "x-content-type-options",
                "referrer-policy": "referrer-policy",
            }
            matched = next((hdr for key, hdr in hdr_map.items() if key in title_l), None)
            if matched:
                if not sh.get(matched):
                    f.validation_status = "confirmed"
                    f.confidence = "confirmed"
                    confirmed += 1
                else:
                    f.validation_status = "false_positive"
                    f.confidence = "firm"
                    false_pos += 1
                f.validated_at = now
                continue
            if "version disclosure" in title_l:
                f.validation_status = "confirmed" if http_res.parsed.get("disclosure_headers") else "false_positive"
                f.confidence = "confirmed"
                confirmed += 1 if f.validation_status == "confirmed" else 0
                false_pos += 1 if f.validation_status == "false_positive" else 0
                f.validated_at = now
                continue

        if f.source_tool == "tls_inspect" and tls_res and tls_res.ok:
            cert = tls_res.parsed.get("certificate") or {}
            if "expired" in f.title.lower():
                f.validation_status = "confirmed" if cert.get("expired") else "false_positive"
                f.confidence = "confirmed"
                f.validated_at = now
                confirmed += 1 if cert.get("expired") else 0
                false_pos += 0 if cert.get("expired") else 1
                continue
            if "self-signed" in f.title.lower():
                f.validation_status = "confirmed" if cert.get("self_signed") else "false_positive"
                f.confidence = "confirmed"
                f.validated_at = now
                confirmed += 1 if cert.get("self_signed") else 0
                false_pos += 0 if cert.get("self_signed") else 1
                continue

        # Never auto-confirm scanner output without safe independent proof
        f.validation_status = "manual_review_required"
        f.validated_at = now
        manual_review += 1

    if finding_id is None:
        assessment.stage = "safe_validation"
    await db.commit()
    return {
        "checked": len(findings),
        "confirmed": confirmed,
        "false_positive": false_pos,
        "manual_review_required": manual_review,
    }


async def run_reporting_agent(
    db: AsyncSession,
    assessment: Assessment,
    report_format: str = "pdf",
    title: str | None = None,
    user_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Agent 6: Generates and stores a real PDF/HTML/JSON/CSV report artifact."""
    from app.core.storage import get_storage
    from app.models.collab import Report

    assets = list((await db.execute(select(Asset).where(Asset.assessment_id == assessment.id))).scalars().all())
    findings = list(
        (await db.execute(select(Finding).where(Finding.assessment_id == assessment.id, Finding.deleted_at.is_(None)))).scalars().all()
    )

    findings_payload = []
    for f in findings:
        evs = list((await db.execute(select(Evidence).where(Evidence.finding_id == f.id))).scalars().all())
        findings_payload.append(
            {
                "id": str(f.id),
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
                "evidence": [
                    {"evidence_type": e.evidence_type, "title": e.title, "content": e.content} for e in evs
                ],
            }
        )

    assets_payload = [
        {
            "asset_type": a.asset_type,
            "hostname": a.hostname,
            "url": a.url,
            "status_code": a.status_code,
            "title": a.title,
        }
        for a in assets
    ]
    report_title = title or f"HackerGPT Security Assessment — {assessment.name}"
    raw_bytes, mime, exec_summary, metrics = generate_report_bytes(
        report_format=report_format,
        title=report_title,
        assessment={
            "id": str(assessment.id),
            "name": assessment.name,
            "primary_target": assessment.primary_target,
            "stage": assessment.stage,
            "intensity": assessment.intensity,
        },
        assets=assets_payload,
        findings=findings_payload,
    )
    report_id = uuid.uuid4()
    key = f"assessments/{assessment.id}/reports/{report_id}.{report_format}"
    meta = get_storage().put_bytes(key, raw_bytes, mime)

    report = Report(
        id=report_id,
        organization_id=assessment.organization_id,
        assessment_id=assessment.id,
        created_by=user_id,
        title=report_title,
        report_format=report_format,
        executive_summary=exec_summary,
        artifact_key=meta["key"],
        size_bytes=meta["size_bytes"],
        sha256=meta["sha256"],
        summary_metrics_json=json.dumps(metrics),
    )
    db.add(report)
    assessment.stage = "reporting"
    await db.commit()
    return {
        "id": str(report.id),
        "title": report.title,
        "report_format": report.report_format,
        "size_bytes": report.size_bytes,
        "sha256": report.sha256,
        "metrics": metrics,
        "mime_type": mime,
    }


async def generate_assessment_plan(
    db: AsyncSession,
    assessment: Assessment,
    user_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Generate a structured assessment plan & queue ApprovalRequest for active checks."""
    ctx = await load_scope_context(db, assessment)
    validator = ScopeValidator(ctx)
    ok_auth, auth_msg = validator.check_authorization()
    if not ok_auth:
        raise ValueError(auth_msg)

    assets = list((await db.execute(select(Asset).where(Asset.assessment_id == assessment.id))).scalars().all())
    techs = list((await db.execute(select(Technology).where(Technology.assessment_id == assessment.id))).scalars().all())

    steps: list[dict[str, Any]] = [
        {
            "step": 1,
            "agent": "recon_agent",
            "tool_id": "dns_recon",
            "risk_level": "passive",
            "requires_approval": False,
            "rationale": "Enumerate public DNS records (A/AAAA/MX/TXT/NS) and SPF/DMARC posture.",
        },
        {
            "step": 2,
            "agent": "recon_agent",
            "tool_id": "http_probe",
            "risk_level": "low",
            "requires_approval": False,
            "rationale": "Inspect security headers, cookies, CORS, exposure headers, and technology fingerprints.",
        },
        {
            "step": 3,
            "agent": "recon_agent",
            "tool_id": "tls_inspect",
            "risk_level": "passive",
            "requires_approval": False,
            "rationale": "Evaluate TLS protocol version, cipher suite, certificate validity, and SANs.",
        },
    ]

    if assessment.intensity in ("balanced", "thorough") or ctx.allow_active_scanning:
        nmap_avail = tool_registry.probe_tool("nmap")
        steps.append(
            {
                "step": 4,
                "agent": "network_agent",
                "tool_id": "nmap",
                "risk_level": "active",
                "requires_approval": True,
                "installed": nmap_avail.installed,
                "rationale": "Perform conservative TCP connect service/version discovery (-sT -Pn -T3) on approved scope.",
            }
        )
        nikto_avail = tool_registry.probe_tool("nikto")
        steps.append(
            {
                "step": 5,
                "agent": "web_agent",
                "tool_id": "nikto",
                "risk_level": "active",
                "requires_approval": True,
                "installed": nikto_avail.installed,
                "rationale": "Run non-destructive web misconfiguration tuning checks (Tuning 2).",
            }
        )
        nuclei_avail = tool_registry.probe_tool("nuclei")
        if nuclei_avail.installed:
            steps.append(
                {
                    "step": 6,
                    "agent": "web_agent",
                    "tool_id": "nuclei",
                    "risk_level": "active",
                    "requires_approval": True,
                    "installed": True,
                    "rationale": "Run safe non-destructive nuclei templates excluding exploit/dos/fuzz tags.",
                }
            )

    steps.append(
        {
            "step": len(steps) + 1,
            "agent": "intel_agent",
            "tool_id": "cwe_kev_correlate",
            "risk_level": "passive",
            "requires_approval": False,
            "rationale": "Deduplicate findings, enrich CWE/CVSS v3.1 scores, and check CISA KEV status.",
        }
    )
    steps.append(
        {
            "step": len(steps) + 1,
            "agent": "validation_agent",
            "tool_id": "safe_reverify",
            "risk_level": "low",
            "requires_approval": False,
            "rationale": "Safely re-verify header/TLS posture without payloads; mark ambiguous items for manual review.",
        }
    )

    plan = {
        "generated_at": datetime.now(UTC).isoformat(),
        "target": assessment.primary_target,
        "intensity": assessment.intensity,
        "discovered_assets": len(assets),
        "discovered_technologies": [t.name for t in techs],
        "steps": steps,
        "requires_human_approval": any(s["requires_approval"] for s in steps),
    }
    assessment.plan_json = json.dumps(plan)

    approval_id = None
    if plan["requires_human_approval"]:
        approval = ApprovalRequest(
            organization_id=assessment.organization_id,
            assessment_id=assessment.id,
            requested_by=user_id,
            action_type="active_security_testing",
            risk_level="active",
            title=f"Approve active testing plan for {assessment.primary_target}",
            rationale="Active network/web checks require explicit human sign-off under HackerGPT safety policy.",
            payload_json=json.dumps({"tools": [s["tool_id"] for s in steps if s["requires_approval"]]}),
            status="pending",
        )
        db.add(approval)
        await db.flush()
        approval_id = str(approval.id)
        assessment.stage = "awaiting_approval"
        assessment.status = "awaiting_approval"
        db.add(
            Notification(
                organization_id=assessment.organization_id,
                level="warning",
                title="Approval Required for Active Testing",
                message=f"Assessment '{assessment.name}' is awaiting sign-off to execute active checks.",
                link=f"/assessments/{assessment.id}",
            )
        )
    else:
        assessment.stage = "planning"

    await db.commit()
    await ws_hub.broadcast(str(assessment.id), "plan_generated", {"plan": plan, "approval_id": approval_id})
    return {**plan, "approval_id": approval_id}
