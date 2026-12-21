import pytest

from app.core.storage import LocalArtifactStorage
from app.security.scope_validator import ScopeContext, ScopeRule, ScopeValidator
from app.tools.executor import _validate_ports_expr, build_safe_argv, tool_executor
from app.tools.registry import tool_registry


def test_tool_registry_probing_distinguishes_python_httpx():
    tools = {t["tool_id"]: t for t in tool_registry.list_with_status(force=True)}
    assert tools["dns_recon"]["installed"] is True
    assert tools["http_probe"]["installed"] is True
    assert tools["tls_inspect"]["installed"] is True
    # ProjectDiscovery httpx is not the Python httpx CLI
    assert tools["pd_httpx"]["install_status"] in ("not_installed", "wrong_binary", "available")
    if tools["pd_httpx"]["binary_path"] and "python" not in tools["pd_httpx"]["status_detail"].lower():
        pass
    assert tools["pd_httpx"]["installed"] is False or "projectdiscovery" in tools["pd_httpx"]["status_detail"].lower()


async def test_executor_blocks_unapproved_active_and_out_of_scope_tools():
    sv = ScopeValidator(
        ScopeContext(
            authorization_confirmed=True,
            authorization_statement="Authorized test RoE",
            targets=[ScopeRule("domain", "example.com")],
            allow_active_scanning=True,
        )
    )
    res_unknown = await tool_executor.execute(
        execution_id="e1", tool_id="rm_rf", target="example.com", scope_validator=sv, approved=True
    )
    assert res_unknown.status == "blocked"

    res_unapproved = await tool_executor.execute(
        execution_id="e2", tool_id="nmap", target="example.com", scope_validator=sv, approved=False
    )
    assert res_unapproved.status == "blocked"

    res_oos = await tool_executor.execute(
        execution_id="e3", tool_id="dns_recon", target="other-domain.net", scope_validator=sv, approved=True
    )
    assert res_oos.status == "blocked"


def test_safe_argv_rejects_shell_injection_and_bad_ports():
    spec = tool_registry.get_spec("nmap")
    assert spec is not None
    with pytest.raises(ValueError):
        build_safe_argv(spec, "/usr/bin/nmap", "example.com; whoami", {}, 60)
    with pytest.raises(ValueError):
        _validate_ports_expr("1-50000")
    assert _validate_ports_expr("22,80,443") == [22, 80, 443]


def test_local_artifact_storage_blocks_traversal(tmp_path):
    store = LocalArtifactStorage(str(tmp_path))
    meta = store.put_bytes("../../evil/report.txt", b"safe-content")
    assert ".." not in meta["key"]
    assert store.get_bytes(meta["key"]) == b"safe-content"
