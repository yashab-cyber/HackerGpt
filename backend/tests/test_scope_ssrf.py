from app.security.scope_validator import ScopeContext, ScopeRule, ScopeValidator, normalize_target_entry
from app.security.ssrf import validate_host_ssrf, validate_url_ssrf


def test_metadata_and_ssrf_blocked_unconditionally():
    for host in ("169.254.169.254", "metadata.google.internal", "169.254.170.2", "fd00:ec2::254"):
        ok, _, _ = validate_host_ssrf(host, allow_local_targets=True)
        assert not ok, f"Expected metadata host {host} to be blocked"

    ok_priv, _, _ = validate_host_ssrf("10.0.0.5", allow_local_targets=False)
    assert not ok_priv
    ok_loop, _, _ = validate_host_ssrf("127.0.0.1", allow_local_targets=False)
    assert not ok_loop
    ok_url, _ = validate_url_ssrf("file:///etc/passwd")
    assert not ok_url
    ok_creds, _ = validate_url_ssrf("https://user:pass@example.com")
    assert not ok_creds


def test_scope_validator_allowlist_wildcard_exclusions():
    ctx = ScopeContext(
        authorization_confirmed=True,
        authorization_statement="Signed RoE #2026-001",
        targets=[
            ScopeRule("wildcard_domain", "*.example.com"),
            ScopeRule("cidr", "93.184.216.0/24"),
        ],
        exclusions=["admin.example.com", "93.184.216.50"],
        allow_active_scanning=False,
    )
    sv = ScopeValidator(ctx)
    assert sv.validate_target("app.example.com")[0]
    assert sv.validate_target("example.com")[0]
    assert not sv.validate_target("evilexample.com")[0]
    assert not sv.validate_target("admin.example.com")[0]  # exclusion wins
    assert sv.validate_target("93.184.216.10")[0]
    assert not sv.validate_target("93.184.216.50")[0]
    assert not sv.validate_target("198.51.100.1")[0]
    assert not sv.validate_target("app.example.com", require_active=True)[0]


def test_scope_requires_authorization_and_rejects_broad_cidr():
    sv = ScopeValidator(ScopeContext(authorization_confirmed=False, authorization_statement=""))
    ok, _ = sv.validate_target("example.com")
    assert not ok

    ok_c, _, _ = normalize_target_entry("cidr", "10.0.0.0/8")
    assert not ok_c
    ok_c2, norm, _ = normalize_target_entry("cidr", "192.0.2.5/24")
    assert ok_c2 and norm == "192.0.2.0/24"
