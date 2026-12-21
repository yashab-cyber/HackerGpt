import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_METADATA_HOSTS = frozenset(
    {
        "metadata.google.internal",
        "metadata.goog",
        "metadata.azure.internal",
        "instance-data",
        "metadata",
    }
)

BLOCKED_METADATA_NETS = (
    ipaddress.ip_network("169.254.169.254/32"),
    ipaddress.ip_network("169.254.170.2/32"),
    ipaddress.ip_network("100.100.100.200/32"),
    ipaddress.ip_network("fd00:ec2::254/128"),
)


def parse_ip_literal(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    cleaned = host.strip().strip("[]")
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        return None


def is_metadata_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return any(ip in net for net in BLOCKED_METADATA_NETS)


def check_ip_ssrf(
    ip: ipaddress.IPv4Address | ipaddress.IPv6Address,
    *,
    allow_local_targets: bool = False,
) -> tuple[bool, str]:
    if is_metadata_ip(ip):
        return False, f"Cloud metadata IP {ip} is unconditionally blocked."
    if ip.is_unspecified or ip.is_multicast:
        return False, f"Unspecified or multicast IP {ip} is blocked."
    if ip.is_link_local and not is_metadata_ip(ip):
        return False, f"Link-local IP {ip} is blocked."
    if (ip.is_private or ip.is_loopback or ip.is_reserved) and not allow_local_targets:
        return (
            False,
            f"Private/loopback/reserved IP {ip} is blocked by SSRF policy unless local lab targets are explicitly permitted.",
        )
    return True, "ok"


def validate_host_ssrf(
    host: str,
    *,
    allow_local_targets: bool = False,
    resolve_dns: bool = False,
) -> tuple[bool, str, list[str]]:
    hostname = host.strip().strip("[]").lower().rstrip(".")
    if not hostname:
        return False, "Empty hostname.", []
    if hostname in BLOCKED_METADATA_HOSTS or hostname.endswith(".metadata.google.internal"):
        return False, f"Metadata hostname '{hostname}' is unconditionally blocked.", []

    literal = parse_ip_literal(hostname)
    if literal is not None:
        ok, reason = check_ip_ssrf(literal, allow_local_targets=allow_local_targets)
        return ok, reason, [str(literal)]

    if hostname == "localhost" and not allow_local_targets:
        return False, "Loopback hostname 'localhost' is blocked unless local lab targets are enabled.", []

    if not resolve_dns:
        return True, "ok", []

    resolved: list[str] = []
    try:
        infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
        for info in infos:
            ip_str = info[4][0]
            if ip_str not in resolved:
                resolved.append(ip_str)
    except socket.gaierror as exc:
        return False, f"DNS resolution failed for '{hostname}': {exc}", []

    for ip_str in resolved:
        ip_obj = parse_ip_literal(ip_str)
        if ip_obj is None:
            continue
        ok, reason = check_ip_ssrf(ip_obj, allow_local_targets=allow_local_targets)
        if not ok:
            return False, f"Resolved address blocked for '{hostname}': {reason}", resolved

    return True, "ok", resolved


def validate_url_ssrf(
    url: str,
    *,
    allow_local_targets: bool = False,
    resolve_dns: bool = False,
) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Unsupported URL scheme '{parsed.scheme}'. Only http and https are allowed."
    if not parsed.hostname:
        return False, "URL is missing a valid hostname."
    if parsed.username or parsed.password:
        return False, "URLs containing embedded credentials are rejected."
    ok, reason, _ = validate_host_ssrf(
        parsed.hostname,
        allow_local_targets=allow_local_targets,
        resolve_dns=resolve_dns,
    )
    return ok, reason
