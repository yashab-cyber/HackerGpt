from sqlalchemy import select

from app.core.totp import totp_at
from app.models.identity import User
from tests.conftest import register_user


async def test_auth_lifecycle_mfa_and_revocation(client):
    reg = await register_user(client, "alice@org-a.example", "Org Alpha")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Me works
    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "owner"

    # Bad password fails
    bad = await client.post("/api/v1/auth/login", json={"email": "alice@org-a.example", "password": "wrong"})
    assert bad.status_code == 401

    # Setup & enable MFA
    setup = await client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    code = totp_at(secret)
    enable = await client.post("/api/v1/auth/mfa/enable", headers=headers, json={"code": code})
    assert enable.status_code == 200

    # Login without MFA now rejected
    no_mfa = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@org-a.example", "password": "StrongPass!123"},
    )
    assert no_mfa.status_code == 401
    assert no_mfa.json()["detail"] == "MFA_REQUIRED"

    # Login with valid TOTP succeeds
    with_mfa = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@org-a.example", "password": "StrongPass!123", "mfa_code": totp_at(secret)},
    )
    assert with_mfa.status_code == 200
    new_headers = {"Authorization": f"Bearer {with_mfa.json()['access_token']}"}

    # Refresh token rotates
    ref = await client.post("/api/v1/auth/refresh", json={"refresh_token": with_mfa.json()["refresh_token"]})
    assert ref.status_code == 200

    # API key auth works and revokes
    ak = await client.post("/api/v1/auth/api-keys", headers=new_headers, json={"name": "CI Key"})
    assert ak.status_code == 201
    raw_key = ak.json()["api_key"]
    assert raw_key.startswith("hgpt_")
    me_key = await client.get("/api/v1/auth/me", headers={"X-API-Key": raw_key})
    assert me_key.status_code == 200
    await client.delete(f"/api/v1/auth/api-keys/{ak.json()['id']}", headers=new_headers)
    me_revoked = await client.get("/api/v1/auth/me", headers={"X-API-Key": raw_key})
    assert me_revoked.status_code == 401

    # Logout invalidates active access tokens
    out = await client.post("/api/v1/auth/logout", headers=new_headers)
    assert out.status_code == 200
    after = await client.get("/api/v1/auth/me", headers=new_headers)
    assert after.status_code == 401


async def test_multi_tenant_isolation_and_rbac(client, test_session_factory):
    a = await register_user(client, "owner@tenant-a.io", "Tenant A")
    b = await register_user(client, "owner@tenant-b.io", "Tenant B")
    ha = {"Authorization": f"Bearer {a['access_token']}"}
    hb = {"Authorization": f"Bearer {b['access_token']}"}

    proj = await client.post("/api/v1/projects", headers=ha, json={"name": "Alpha Secret", "environment": "staging"})
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # Tenant B cannot access Tenant A's project
    assert (await client.get(f"/api/v1/projects/{pid}", headers=hb)).status_code == 404
    assert (await client.delete(f"/api/v1/projects/{pid}", headers=hb)).status_code == 404

    # Downgrade Tenant B user to viewer -> cannot create projects
    async with test_session_factory() as db:
        user_b = (await db.execute(select(User).where(User.email == "owner@tenant-b.io"))).scalar_one()
        user_b.role = "viewer"
        await db.commit()
    assert (await client.post("/api/v1/projects", headers=hb, json={"name": "Forbidden"})).status_code == 403
