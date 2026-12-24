import json

from sqlalchemy import select

from app.models.identity import Integration
from app.orchestrator.state_machine import recover_interrupted_executions
from tests.conftest import register_user


async def test_full_authorized_assessment_workflow_and_reports(client, loopback_server, test_session_factory):
    reg = await register_user(client, "lead@secops.example", "SecOps Corp")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # 1. Create project
    p = await client.post("/api/v1/projects", headers=headers, json={"name": "Loopback Lab", "environment": "lab"})
    assert p.status_code == 201
    pid = p.json()["id"]

    # 2. Create authorized assessment targeting real local loopback fixture
    a = await client.post(
        "/api/v1/assessments",
        headers=headers,
        json={
            "project_id": pid,
            "name": "Lab Web Review",
            "objective": "Verify headers, tech detection, CORS, cookies, and reporting.",
            "primary_target": loopback_server,
            "intensity": "balanced",
            "authorization_confirmed": True,
            "authorization_statement": "Internal automated test fixture authorization.",
            "allow_active_scanning": False,
            "allow_local_targets": True,
        },
    )
    assert a.status_code == 201, a.text
    aid = a.json()["id"]

    # 3. Validate scope
    vs = await client.post(f"/api/v1/assessments/{aid}/validate-scope", headers=headers)
    assert vs.status_code == 200
    assert vs.json()["validated"] is True
    assert vs.json()["stage"] == "scope_validated"

    # 4. Run REAL passive reconnaissance against loopback fixture
    rec = await client.post(f"/api/v1/assessments/{aid}/recon", headers=headers)
    assert rec.status_code == 200, rec.text
    assert rec.json()["technologies_found"] >= 2

    # 5. Fetch workspace details & verify real findings derived from loopback headers
    detail = (await client.get(f"/api/v1/assessments/{aid}", headers=headers)).json()
    tech_names = {t["name"] for t in detail["technologies"]}
    assert "Nginx" in tech_names
    assert "Express.js" in tech_names
    assert "Next.js" in tech_names
    titles = " ".join(f["title"] for f in detail["findings"])
    assert "Content-Security-Policy" in titles
    assert "CORS" in titles
    assert "Disclosure" in titles
    assert "/openapi.json" in titles

    # 6. Run AI Analysis (honestly deterministic without LLM key)
    analysis = (await client.post(f"/api/v1/assessments/{aid}/analyze", headers=headers)).json()
    assert analysis["mode"] == "local_deterministic"
    assert analysis["llm_configured"] is False

    # 7. Run Safe Validation (re-checks loopback HTTP headers non-destructively)
    val = (await client.post(f"/api/v1/assessments/{aid}/validate-findings", headers=headers)).json()
    assert val["confirmed"] >= 2

    # 8. AI Assistant Chat returns separate tool cards and honest unconfigured banner
    chat = await client.post(
        "/api/v1/ai/chat",
        headers=headers,
        json={"assessment_id": aid, "message": "What technologies does this website use?"},
    )
    assert chat.status_code == 200
    meta = chat.json()["message"]["metadata"]
    assert meta["llm_configured"] is False
    assert len(meta["tool_cards"]) >= 1
    assert "Next.js" in chat.json()["message"]["content"]

    # 9. Generate & download PDF, HTML, JSON, CSV reports
    for fmt in ("pdf", "html", "json", "csv"):
        rep = await client.post("/api/v1/reports", headers=headers, json={"assessment_id": aid, "report_format": fmt})
        assert rep.status_code == 201, rep.text
        dl = await client.get(f"/api/v1/reports/{rep.json()['id']}/download", headers=headers)
        assert dl.status_code == 200
        if fmt == "pdf":
            assert dl.content.startswith(b"%PDF-")
        elif fmt == "html":
            assert b"HackerGPT Authorized Security Assessment Report" in dl.content
        elif fmt == "json":
            parsed = json.loads(dl.content)
            assert parsed["metrics"]["total_findings"] >= 4
        elif fmt == "csv":
            assert b"Title,Severity,CVSS" in dl.content

    # 10. Remediation lifecycle & finding patch
    fid = detail["findings"][0]["id"]
    up = await client.patch(f"/api/v1/findings/{fid}", headers=headers, json={"remediation_status": "acknowledged"})
    assert up.status_code == 200
    task = await client.post(f"/api/v1/findings/{fid}/remediation", headers=headers, json={"title": "Deploy CSP"})
    assert task.status_code == 201

    # 11. Plan & Approval workflow (rejected cleanly leaves state paused)
    plan = await client.post(f"/api/v1/assessments/{aid}/plan", headers=headers)
    assert plan.status_code == 200
    assert plan.json()["requires_human_approval"] is True
    rej = await client.post(
        f"/api/v1/assessments/{aid}/approve",
        headers=headers,
        json={"approval_id": plan.json()["approval_id"], "decision": "rejected", "decision_note": "Defer"},
    )
    assert rej.status_code == 200

    # 12. Dashboard reflects REAL DB counts
    dash = (await client.get("/api/v1/dashboard/summary", headers=headers)).json()
    assert dash["total_assessments"] == 1
    assert dash["total_vulnerabilities"] >= 4

    # 13. Integration secrets stored encrypted and never returned in API
    save_int = await client.put(
        "/api/v1/integrations/openai",
        headers=headers,
        json={"enabled": True, "public_settings": {"model": "gpt-4o-mini"}, "secrets": {"api_key": "sk-super-secret-xyz"}},
    )
    assert save_int.status_code == 200
    listed = (await client.get("/api/v1/integrations", headers=headers)).json()
    assert "sk-super-secret-xyz" not in json.dumps(listed)
    async with test_session_factory() as db:
        row = (await db.execute(select(Integration).where(Integration.provider == "openai"))).scalar_one()
        assert "sk-super-secret-xyz" not in row.encrypted_config

    # 14. Startup recovery handles interrupted executions gracefully
    async with test_session_factory() as db:
        recov = await recover_interrupted_executions(db)
        assert isinstance(recov["tools_interrupted"], int)

    # 15. Audit logs & health check
    logs = await client.get("/api/v1/audit-logs", headers=headers)
    assert logs.status_code == 200 and len(logs.json()) >= 5
    health = await client.get("/api/v1/health")
    assert health.status_code == 200 and health.json()["status"] == "healthy"
