import re
import shutil
import subprocess
import sys

from app.tools.base import ToolAvailability, ToolSpec

TOOL_SPECS: dict[str, ToolSpec] = {
    "dns_recon": ToolSpec(
        tool_id="dns_recon",
        name="DNS Reconnaissance (dnspython)",
        category="recon",
        description="Passive DNS record enumeration (A, AAAA, CNAME, MX, TXT, NS, SOA) plus SPF/DMARC checks.",
        execution_kind="builtin_python",
        risk_level="passive",
        requires_approval=False,
        timeout_seconds=30,
        execution_requirements="Built-in Python dnspython library (always available).",
        input_schema={
            "type": "object",
            "properties": {"record_types": {"type": "array", "items": {"type": "string"}}},
        },
        safe_defaults_note="Read-only DNS queries only; no zone transfers or brute-forcing.",
    ),
    "http_probe": ToolSpec(
        tool_id="http_probe",
        name="HTTP Security & Tech Probe",
        category="web",
        description=(
            "Safe HTTP(S) GET inspection analyzing security headers, cookie flags, CORS, "
            "information disclosure, technology fingerprints, and common metadata endpoints."
        ),
        execution_kind="builtin_python",
        risk_level="low",
        requires_approval=False,
        timeout_seconds=30,
        execution_requirements="Built-in Python httpx library with SSRF & redirect hop scope checks.",
        input_schema={
            "type": "object",
            "properties": {
                "check_metadata_paths": {"type": "boolean", "default": True},
                "max_redirects": {"type": "integer", "minimum": 0, "maximum": 5, "default": 3},
            },
        },
        safe_defaults_note="GET/HEAD only, redirects re-validated against scope, no payloads.",
    ),
    "tls_inspect": ToolSpec(
        tool_id="tls_inspect",
        name="TLS Certificate & Protocol Inspector",
        category="tls",
        description="Inspects TLS version, negotiated cipher suite, certificate validity, SANs, and expiry.",
        execution_kind="builtin_python",
        risk_level="passive",
        requires_approval=False,
        timeout_seconds=20,
        execution_requirements="Built-in Python ssl + cryptography libraries.",
        input_schema={
            "type": "object",
            "properties": {"port": {"type": "integer", "minimum": 1, "maximum": 65535, "default": 443}},
        },
        safe_defaults_note="Single standard TLS handshake; no renegotiation or DoS tests.",
    ),
    "nmap": ToolSpec(
        tool_id="nmap",
        name="Nmap Service Discovery",
        category="network",
        description="Authorized port and service/version detection using non-destructive TCP connect scan.",
        execution_kind="cli_binary",
        binary_names=("nmap",),
        risk_level="active",
        requires_approval=True,
        timeout_seconds=180,
        execution_requirements="nmap binary in PATH; requires explicit scope approval.",
        input_schema={
            "type": "object",
            "properties": {
                "top_ports": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
                "ports": {"type": "string", "description": "Optional bounded comma/range list e.g. 22,80,443"},
                "service_version": {"type": "boolean", "default": True},
            },
        },
        safe_defaults_note="Uses -sT -Pn -T3 -oX - with no intrusive/exploit NSE scripts.",
    ),
    "nikto": ToolSpec(
        tool_id="nikto",
        name="Nikto Web Config Scanner",
        category="web",
        description="Web server misconfiguration scanner with conservative tuning and timeout limits.",
        execution_kind="cli_binary",
        binary_names=("nikto",),
        risk_level="active",
        requires_approval=True,
        timeout_seconds=240,
        execution_requirements="nikto binary in PATH; requires explicit scope approval.",
        input_schema={
            "type": "object",
            "properties": {
                "tuning": {"type": "string", "default": "2", "description": "Nikto tuning (default 2: misconfig/info)"},
                "ssl": {"type": "boolean", "default": False},
            },
        },
        safe_defaults_note="Restricted to tuning=2 (misconfiguration/default files), maxtime capped.",
    ),
    "masscan": ToolSpec(
        tool_id="masscan",
        name="Masscan (Rate-Limited)",
        category="network",
        description="Strictly rate-limited TCP port discovery restricted to approved CIDR/IP scope.",
        execution_kind="cli_binary",
        binary_names=("masscan",),
        risk_level="intrusive",
        requires_approval=True,
        timeout_seconds=180,
        execution_requirements="masscan binary + CAP_NET_RAW or root in isolated sandbox; strictly approval-gated.",
        input_schema={
            "type": "object",
            "properties": {
                "ports": {"type": "string", "default": "80,443,22,8080,8443"},
                "rate": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
            },
        },
        safe_defaults_note="Rate strictly capped at <= 500 pps and CIDR <= /24.",
    ),
    "subfinder": ToolSpec(
        tool_id="subfinder",
        name="Subfinder (Passive Subdomains)",
        category="recon",
        description="Passive subdomain enumeration from public certificate transparency and OSINT sources.",
        execution_kind="cli_binary",
        binary_names=("subfinder",),
        risk_level="passive",
        requires_approval=False,
        timeout_seconds=120,
        execution_requirements="ProjectDiscovery subfinder binary in PATH.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Passive OSINT queries only (-silent).",
    ),
    "amass": ToolSpec(
        tool_id="amass",
        name="OWASP Amass (Passive Mode)",
        category="recon",
        description="Passive attack surface mapping and subdomain discovery (-passive).",
        execution_kind="cli_binary",
        binary_names=("amass",),
        risk_level="passive",
        requires_approval=False,
        timeout_seconds=180,
        execution_requirements="OWASP amass binary in PATH.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Enforces 'enum -passive' only.",
    ),
    "pd_httpx": ToolSpec(
        tool_id="pd_httpx",
        name="ProjectDiscovery httpx",
        category="recon",
        description="Fast HTTP probing & tech detection CLI (distinguished from Python httpx CLI).",
        execution_kind="cli_binary",
        binary_names=("pd-httpx", "httpx"),
        risk_level="low",
        requires_approval=False,
        timeout_seconds=90,
        execution_requirements="ProjectDiscovery httpx binary in PATH (not Python httpx package CLI).",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Probes target with title, status-code, and tech-detect only.",
    ),
    "nuclei": ToolSpec(
        tool_id="nuclei",
        name="Nuclei (Safe Templates Only)",
        category="web",
        description="Template-based misconfiguration and exposure scanner excluding destructive/exploit tags.",
        execution_kind="cli_binary",
        binary_names=("nuclei",),
        risk_level="active",
        requires_approval=True,
        timeout_seconds=240,
        execution_requirements="ProjectDiscovery nuclei binary + templates in PATH; approval-gated.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="-tags info,misconfig,exposure,tech,headers,ssl -etags dos,exploit,intrusive,fuzz,bruteforce,rce",
    ),
    "testssl": ToolSpec(
        tool_id="testssl",
        name="testssl.sh",
        category="tls",
        description="Deep TLS cipher, protocol, and certificate configuration assessment.",
        execution_kind="cli_binary",
        binary_names=("testssl.sh", "testssl"),
        risk_level="low",
        requires_approval=False,
        timeout_seconds=180,
        execution_requirements="testssl.sh script in PATH.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Outputs JSON with conservative connection settings.",
    ),
    "theharvester": ToolSpec(
        tool_id="theharvester",
        name="theHarvester (OSINT)",
        category="recon",
        description="Public OSINT collection for domains, hosts, and publicly listed emails.",
        execution_kind="cli_binary",
        binary_names=("theHarvester", "theharvester"),
        risk_level="passive",
        requires_approval=False,
        timeout_seconds=120,
        execution_requirements="theHarvester CLI installed in PATH.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Passive public search engines only.",
    ),
    "owasp_zap": ToolSpec(
        tool_id="owasp_zap",
        name="OWASP ZAP (Baseline)",
        category="web",
        description="OWASP ZAP baseline passive/spider web security assessment.",
        execution_kind="cli_binary",
        binary_names=("zap-baseline.py", "zap.sh", "zaproxy"),
        risk_level="active",
        requires_approval=True,
        timeout_seconds=300,
        execution_requirements="OWASP ZAP CLI or configured ZAP daemon; approval-gated.",
        input_schema={"type": "object", "properties": {}},
        safe_defaults_note="Baseline passive checks only; active attacks disabled.",
    ),
}


def _run_probe(cmd: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.returncode, (proc.stdout + "\n" + proc.stderr).strip()
    except Exception as exc:
        return -1, str(exc)


class ToolRegistry:
    """Discovers and caches real local installation status for every tool."""

    def __init__(self) -> None:
        self._cache: dict[str, ToolAvailability] = {}

    def list_specs(self) -> list[ToolSpec]:
        return list(TOOL_SPECS.values())

    def get_spec(self, tool_id: str) -> ToolSpec | None:
        return TOOL_SPECS.get(tool_id)

    def probe_tool(self, tool_id: str, force: bool = False) -> ToolAvailability:
        if not force and tool_id in self._cache:
            return self._cache[tool_id]
        spec = TOOL_SPECS.get(tool_id)
        if spec is None:
            return ToolAvailability(tool_id, False, "unknown", "unknown", None, "Unknown tool ID.")

        if spec.execution_kind == "builtin_python":
            ver = f"python-{sys.version_info.major}.{sys.version_info.minor}"
            avail = ToolAvailability(
                tool_id=tool_id,
                installed=True,
                install_status="available",
                version=ver,
                binary_path=sys.executable,
                status_detail="Built-in Python module ready.",
            )
            self._cache[tool_id] = avail
            return avail

        binary_path: str | None = None
        for name in spec.binary_names:
            found = shutil.which(name)
            if found:
                binary_path = found
                break

        if not binary_path:
            avail = ToolAvailability(
                tool_id=tool_id,
                installed=False,
                install_status="not_installed",
                version="not installed",
                binary_path=None,
                status_detail=f"Binary not found in PATH (searched: {', '.join(spec.binary_names)}).",
            )
            self._cache[tool_id] = avail
            return avail

        # Verify actual binary identity & version safely
        if tool_id == "pd_httpx":
            rc, out = _run_probe([binary_path, "-version"])
            if "projectdiscovery" not in out.lower() and "current version" not in out.lower():
                avail = ToolAvailability(
                    tool_id=tool_id,
                    installed=False,
                    install_status="wrong_binary",
                    version="incompatible",
                    binary_path=binary_path,
                    status_detail=(
                        f"'{binary_path}' is not ProjectDiscovery httpx (likely Python httpx CLI). "
                        "Use built-in 'http_probe' instead or install ProjectDiscovery httpx as 'pd-httpx'."
                    ),
                )
                self._cache[tool_id] = avail
                return avail
            version = self._extract_version(out)
        elif tool_id == "nmap":
            _, out = _run_probe([binary_path, "--version"])
            version = self._extract_version(out)
        elif tool_id == "masscan":
            _, out = _run_probe([binary_path, "--version"])
            version = self._extract_version(out)
        elif tool_id == "nikto":
            _, out = _run_probe([binary_path, "-Version"])
            version = self._extract_version(out) or "detected"
        elif tool_id in ("subfinder", "nuclei", "amass"):
            _, out = _run_probe([binary_path, "-version"])
            version = self._extract_version(out) or "detected"
        else:
            version = "detected"

        avail = ToolAvailability(
            tool_id=tool_id,
            installed=True,
            install_status="available",
            version=version,
            binary_path=binary_path,
            status_detail=f"Installed at {binary_path}.",
        )
        self._cache[tool_id] = avail
        return avail

    @staticmethod
    def _extract_version(text: str) -> str:
        m = re.search(r"(\d+\.\d+(?:\.\d+)?)", text or "")
        return m.group(1) if m else "detected"

    def list_with_status(self, force: bool = False) -> list[dict]:
        rows = []
        for spec in TOOL_SPECS.values():
            avail = self.probe_tool(spec.tool_id, force=force)
            rows.append(
                {
                    "tool_id": spec.tool_id,
                    "name": spec.name,
                    "category": spec.category,
                    "description": spec.description,
                    "execution_kind": spec.execution_kind,
                    "version": avail.version,
                    "installed": avail.installed,
                    "install_status": avail.install_status,
                    "binary_path": avail.binary_path,
                    "status_detail": avail.status_detail,
                    "supported_os": list(spec.supported_os),
                    "risk_level": spec.risk_level,
                    "requires_approval": spec.requires_approval,
                    "timeout_seconds": spec.timeout_seconds,
                    "max_memory_mb": spec.max_memory_mb,
                    "scope_restrictions": spec.scope_restrictions,
                    "execution_requirements": spec.execution_requirements,
                    "input_schema": spec.input_schema,
                    "safe_defaults_note": spec.safe_defaults_note,
                }
            )
        return rows


tool_registry = ToolRegistry()
