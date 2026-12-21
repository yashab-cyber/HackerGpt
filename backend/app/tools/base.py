from dataclasses import dataclass, field
from typing import Any, Literal

RiskLevel = Literal["passive", "low", "active", "intrusive"]


@dataclass
class ToolSpec:
    tool_id: str
    name: str
    category: str  # recon|web|network|tls
    description: str
    execution_kind: Literal["builtin_python", "cli_binary", "external_api"]
    binary_names: tuple[str, ...] = ()
    supported_os: tuple[str, ...] = ("linux", "darwin")
    risk_level: RiskLevel = "passive"
    requires_approval: bool = False
    timeout_seconds: int = 120
    max_memory_mb: int = 512
    scope_restrictions: str = "Explicitly authorized targets only; exclusions always override."
    execution_requirements: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    safe_defaults_note: str = ""


@dataclass
class ToolAvailability:
    tool_id: str
    installed: bool
    install_status: str  # available|not_installed|wrong_binary|not_configured
    version: str
    binary_path: str | None
    status_detail: str


@dataclass
class ToolExecutionResult:
    ok: bool
    status: str  # completed|failed|blocked|timed_out|cancelled|unavailable
    tool_id: str
    target: str
    argv_preview: str = ""
    stdout: str = ""
    stderr: str = ""
    parsed: dict[str, Any] = field(default_factory=dict)
    exit_code: int | None = None
    duration_ms: int = 0
    error_message: str = ""
