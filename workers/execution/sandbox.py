"""Sandbox configuration builder for isolated container tool execution."""

from typing import Any


def build_docker_sandbox_args(
    *,
    image: str,
    tool_argv: list[str],
    memory_limit: str = "512m",
    cpu_limit: str = "1.0",
    network_mode: str = "none",
) -> list[str]:
    """Generate hardened non-root Docker invocation flags (when Docker daemon is available)."""
    return [
        "docker",
        "run",
        "--rm",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=1000:1000",
        f"--memory={memory_limit}",
        f"--cpus={cpu_limit}",
        f"--network={network_mode}",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=64m",
        image,
        *tool_argv,
    ]


def sandbox_profile() -> dict[str, Any]:
    return {
        "read_only_rootfs": True,
        "non_root_uid": 1000,
        "cap_drop": ["ALL"],
        "no_new_privileges": True,
        "tmpfs_noexec": True,
    }
