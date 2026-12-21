import ipaddress
import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

from app.core.config import get_settings
from app.security.ssrf import parse_ip_literal, validate_host_ssrf

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?!-)[a-z0-9-]{1,63}(?<!-)(\.(?!-)[a-z0-9-]{1,63}(?<!-))*$"
)


def extract_host(raw: str) -> str:
    value = raw.strip()
    if "://" in value:
        parsed = urlparse(value)
        return (parsed.hostname or "").strip().lower().rstrip(".")
    # Strip trailing path if someone passes example.com/foo
    if "/" in value:
        # Preserve CIDR notation like 10.0.0.0/24
        try:
            ipaddress.ip_network(value, strict=False)
            return value
        except ValueError:
            value = value.split("/", 1)[0]
    if value.startswith("[") and "]" in value:
        return value[1 : value.index("]")].lower()
    if value.count(":") == 1 and parse_ip_literal(value) is None:
        host_part, port_part = value.rsplit(":", 1)
        if port_part.isdigit():
            value = host_part
    return value.strip().lower().rstrip(".")


def normalize_target_entry(target_type: str, raw_value: str) -> tuple[bool, str, str]:
    """Validate and normalize a target entry. Returns (ok, normalized_value, error)."""
    val = raw_value.strip()
    if not val:
        return False, "", "Target value cannot be empty."

    if target_type == "url":
        parsed = urlparse(val)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False, "", "URL target must use http:// or https:// with a valid hostname."
        if parsed.username or parsed.password:
            return False, "", "URL targets must not contain embedded credentials."
        return True, val.rstrip("/"), ""

    if target_type == "ip":
        ip_obj = parse_ip_literal(val)
        if ip_obj is None:
            return False, "", f"Invalid IP address: '{val}'."
        return True, str(ip_obj), ""

    if target_type == "cidr":
        try:
            net = ipaddress.ip_network(val, strict=False)
        except ValueError:
            return False, "", f"Invalid CIDR range: '{val}'."
        # Guard against overly broad internet-wide scans
        min_prefix = 24 if net.version == 4 else 112
        if net.prefixlen < min_prefix:
            return (
                False,
                "",
                f"CIDR '{net}' is too broad. Maximum allowed block size is /{min_prefix}.",
            )
        return True, str(net), ""

    if target_type == "wildcard_domain":
        lowered = val.lower().rstrip(".")
        if not lowered.startswith("*."):
            return False, "", "Wildcard domain must start with '*.' (e.g. '*.example.com')."
        base = lowered[2:]
        if not _DOMAIN_RE.match(base) or "." not in base:
            return False, "", f"Invalid wildcard domain base: '{base}'."
        return True, f"*.{base}", ""

    if target_type == "domain":
        lowered = extract_host(val)
        if lowered == "localhost" or _DOMAIN_RE.match(lowered):
            return True, lowered, ""
        return False, "", f"Invalid domain name: '{val}'."

    return False, "", f"Unsupported target type: '{target_type}'."


def _matches_pattern(candidate_host: str, target_type: str, pattern: str) -> bool:
    cand = candidate_host.strip().lower().rstrip(".")
    pat = pattern.strip().lower().rstrip(".")

    if target_type == "url":
        pat_host = extract_host(pat)
        return cand == pat_host

    if target_type == "domain":
        return cand == pat

    if target_type == "wildcard_domain":
        if not pat.startswith("*."):
            return False
        suffix = pat[2:]
        return cand == suffix or cand.endswith("." + suffix)

    if target_type == "ip":
        cand_ip = parse_ip_literal(cand)
        pat_ip = parse_ip_literal(pat)
        return cand_ip is not None and pat_ip is not None and cand_ip == pat_ip

    if target_type == "cidr":
        cand_ip = parse_ip_literal(cand)
        if cand_ip is not None:
            try:
                return cand_ip in ipaddress.ip_network(pat, strict=False)
            except ValueError:
                return False
        try:
            cand_net = ipaddress.ip_network(cand, strict=False)
            pat_net = ipaddress.ip_network(pat, strict=False)
            return cand_net.subnet_of(pat_net)
        except (ValueError, TypeError):
            return False

    return False


@dataclass
class ScopeRule:
    target_type: str
    value: str


@dataclass
class ScopeContext:
    authorization_confirmed: bool
    authorization_statement: str
    targets: list[ScopeRule] = field(default_factory=list)
    exclusions: list[str] = field(default_factory=list)
    allow_local_targets: bool = False
    allow_active_scanning: bool = False
    allowed_ports: list[int] = field(default_factory=list)
    max_requests_per_min: int = 30

    @property
    def effective_allow_local(self) -> bool:
        return bool(self.allow_local_targets and get_settings().ALLOW_LOCAL_TARGETS)


class ScopeValidator:
    """Enforces authorization confirmation, target allowlists, exclusions, and SSRF policy."""

    def __init__(self, context: ScopeContext) -> None:
        self.ctx = context

    def check_authorization(self) -> tuple[bool, str]:
        if not self.ctx.authorization_confirmed:
            return False, "Explicit target authorization confirmation is required."
        if len((self.ctx.authorization_statement or "").strip()) < 10:
            return False, "Authorization statement must document permission/ownership (>= 10 characters)."
        if not self.ctx.targets:
            return False, "At least one authorized scope target must be defined."
        return True, "ok"

    def is_excluded(self, candidate: str) -> bool:
        host = extract_host(candidate)
        for ex in self.ctx.exclusions:
            ex_norm = ex.strip().lower().rstrip(".")
            if not ex_norm:
                continue
            if ex_norm.startswith("*.") and _matches_pattern(host, "wildcard_domain", ex_norm):
                return True
            if "/" in ex_norm and _matches_pattern(host, "cidr", ex_norm):
                return True
            if parse_ip_literal(ex_norm) is not None and _matches_pattern(host, "ip", ex_norm):
                return True
            if host == extract_host(ex_norm):
                return True
        return False

    def validate_target(
        self,
        candidate: str,
        *,
        resolve_dns: bool = False,
        require_active: bool = False,
        ports: list[int] | None = None,
    ) -> tuple[bool, str]:
        ok_auth, auth_reason = self.check_authorization()
        if not ok_auth:
            return False, auth_reason

        if require_active and not self.ctx.allow_active_scanning:
            return False, "Active scanning is disabled in this assessment scope."

        if ports and self.ctx.allowed_ports:
            disallowed = [p for p in ports if p not in self.ctx.allowed_ports]
            if disallowed:
                return False, f"Ports {disallowed} are outside allowed scope ports."

        if not candidate or not candidate.strip():
            return False, "Empty target."

        host = extract_host(candidate)
        if not host:
            return False, f"Could not extract a valid hostname or IP from '{candidate}'."

        if self.is_excluded(host):
            return False, f"Target '{host}' is explicitly excluded from scope."

        in_allowlist = any(_matches_pattern(host, rule.target_type, rule.value) for rule in self.ctx.targets)
        if not in_allowlist:
            return False, f"Target '{host}' is outside the authorized assessment scope."

        # Check SSRF policy (for CIDR, check network address + broadcast/edge; otherwise check host)
        if "/" in host:
            try:
                net = ipaddress.ip_network(host, strict=False)
                for sample_ip in (net.network_address, net.broadcast_address):
                    ok_ip, reason, _ = validate_host_ssrf(
                        str(sample_ip),
                        allow_local_targets=self.ctx.effective_allow_local,
                        resolve_dns=False,
                    )
                    if not ok_ip:
                        return False, reason
                return True, "in_scope"
            except ValueError:
                return False, f"Invalid CIDR target '{host}'."

        ok_ssrf, ssrf_reason, _ = validate_host_ssrf(
            host,
            allow_local_targets=self.ctx.effective_allow_local,
            resolve_dns=resolve_dns,
        )
        if not ok_ssrf:
            return False, ssrf_reason

        return True, "in_scope"
