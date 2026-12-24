"""Centralized, scope-enforced, allowlisted tool execution engine."""

import asyncio
import json
import os
import re
import resource
import shlex
import signal
import socket
import ssl
import time
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse

import dns.asyncresolver
import httpx
from cryptography import x509

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.core.storage import get_storage
from app.security.prompt_guard import sanitize_scalar_arg
from app.security.scope_validator import ScopeValidator, extract_host
from app.tools.base import ToolExecutionResult, ToolSpec
from app.tools.parsers.scanners import (
    fingerprint_technologies,
    parse_line_domains,
    parse_masscan_json,
    parse_nikto_output,
    parse_nmap_xml,
    parse_nuclei_jsonl,
    parse_testssl_json,
)
from app.tools.registry import tool_registry

_PORT_LIST_RE = re.compile(r"^\d{1,5}(-\d{1,5})?(,\d{1,5}(-\d{1,5})?)*$")
_TUNING_RE = re.compile(r"^[0-9a-cx]{1,5}$", re.IGNORECASE)
_RECORD_TYPES_ALLOWLIST = frozenset({"A", "AAAA", "CNAME", "MX", "TXT", "NS", "SOA"})

# Track active subprocesses for emergency cancellation
_ACTIVE_PROCS: dict[str, asyncio.subprocess.Process] = {}


def cancel_active_process(execution_id: str) -> bool:
    proc = _ACTIVE_PROCS.get(execution_id)
    if proc is None or proc.returncode is not None:
        return False
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        return True
    except ProcessLookupError:
        return False


def _apply_rlimits(timeout_seconds: int, max_memory_mb: int) -> None:
    try:
        os.setsid()
    except OSError:
        pass
    try:
        cpu_limit = max(10, int(timeout_seconds))
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_limit, cpu_limit + 5))
    except (ValueError, OSError):
        pass
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
    except (ValueError, OSError):
        pass
    # Note: RLIMIT_AS can break some Go/Perl runtimes; set generous ceiling when requested
    if max_memory_mb >= 512:
        try:
            mem_bytes = max_memory_mb * 1024 * 1024
            # Only lower if higher than current soft limit
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            if hard == resource.RLIM_INFINITY or mem_bytes < hard:
                resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, hard))
        except (ValueError, OSError):
            pass


def _validate_ports_expr(expr: str) -> list[int]:
    if not _PORT_LIST_RE.match(expr):
        raise ValueError("Invalid port expression. Use digits, commas, and ranges (e.g. 22,80,443).")
    ports: list[int] = []
    for part in expr.split(","):
        if "-" in part:
            lo_s, hi_s = part.split("-", 1)
            lo, hi = int(lo_s), int(hi_s)
            if lo < 1 or hi > 65535 or lo > hi or (hi - lo) > 1000:
                raise ValueError("Port range must be within 1-65535 and span at most 1000 ports.")
            ports.extend(range(lo, hi + 1))
        else:
            p = int(part)
            if p < 1 or p > 65535:
                raise ValueError("Ports must be between 1 and 65535.")
            ports.append(p)
    return ports


def build_safe_argv(
    spec: ToolSpec,
    binary_path: str,
    target: str,
    params: dict[str, Any],
    timeout_seconds: int,
) -> list[str]:
    """Construct a strict allowlisted argv list. Never accepts AI shell strings."""
    safe_target = sanitize_scalar_arg(target, max_len=256)
    host = extract_host(safe_target)

    if spec.tool_id == "nmap":
        argv = [binary_path, "-sT", "-Pn", "-T3", "--max-retries", "2", "-oX", "-"]
        if params.get("service_version", True):
            argv.append("-sV")
            argv.extend(["--version-light"])
        ports_expr = str(params.get("ports", "")).strip()
        if ports_expr:
            _validate_ports_expr(ports_expr)
            argv.extend(["-p", ports_expr])
        else:
            top_ports = max(1, min(int(params.get("top_ports", 100)), 1000))
            argv.extend(["--top-ports", str(top_ports)])
        argv.append(host)
        return argv

    if spec.tool_id == "nikto":
        tuning = str(params.get("tuning", "2")).strip()
        if not _TUNING_RE.match(tuning):
            tuning = "2"
        url_target = safe_target if safe_target.startswith(("http://", "https://")) else f"http://{host}"
        argv = [
            binary_path,
            "-h",
            url_target,
            "-Tuning",
            tuning,
            "-maxtime",
            str(min(timeout_seconds, 180)),
            "-nointeractive",
            "-Format",
            "json",
        ]
        if params.get("ssl"):
            argv.append("-ssl")
        return argv

    if spec.tool_id == "masscan":
        ports_expr = str(params.get("ports", "80,443,22,8080,8443")).strip()
        _validate_ports_expr(ports_expr)
        rate = max(1, min(int(params.get("rate", 100)), 500))
        return [binary_path, host, "-p", ports_expr, "--rate", str(rate), "-oJ", "-"]

    if spec.tool_id == "subfinder":
        return [binary_path, "-d", host, "-silent", "-all"]

    if spec.tool_id == "amass":
        return [binary_path, "enum", "-passive", "-d", host, "-norecursive"]

    if spec.tool_id == "pd_httpx":
        url_target = safe_target if safe_target.startswith(("http://", "https://")) else f"https://{host}"
        return [binary_path, "-u", url_target, "-silent", "-json", "-title", "-tech-detect", "-status-code"]

    if spec.tool_id == "nuclei":
        url_target = safe_target if safe_target.startswith(("http://", "https://")) else f"https://{host}"
        return [
            binary_path,
            "-u",
            url_target,
            "-tags",
            "info,misconfig,exposure,tech,headers,ssl",
            "-etags",
            "dos,exploit,intrusive,fuzz,bruteforce,rce",
            "-jsonl",
            "-silent",
            "-rl",
            "10",
            "-c",
            "5",
        ]

    if spec.tool_id == "testssl":
        return [binary_path, "--quiet", "--jsonfile", "/dev/stdout", host]

    if spec.tool_id == "theharvester":
        return [binary_path, "-d", host, "-b", "crtsh,duckduckgo"]

    if spec.tool_id == "owasp_zap":
        url_target = safe_target if safe_target.startswith(("http://", "https://")) else f"https://{host}"
        return [binary_path, "-t", url_target, "-I"]

    raise ValueError(f"No safe argv builder registered for tool '{spec.tool_id}'.")


def _parse_cli_output(tool_id: str, stdout: str) -> dict[str, Any]:
    if tool_id == "nmap":
        return parse_nmap_xml(stdout)
    if tool_id == "masscan":
        return parse_masscan_json(stdout)
    if tool_id == "nikto":
        return parse_nikto_output(stdout)
    if tool_id == "nuclei":
        return parse_nuclei_jsonl(stdout)
    if tool_id in ("subfinder", "amass"):
        return parse_line_domains(stdout)
    if tool_id == "testssl":
        return parse_testssl_json(stdout)
    return {"raw_lines": [line for line in stdout.splitlines()[:200] if line.strip()]}


async def _run_dns_recon(target: str, params: dict[str, Any]) -> ToolExecutionResult:
    t0 = time.monotonic()
    host = extract_host(target)
    requested = params.get("record_types") or ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SOA"]
    record_types = [r.upper() for r in requested if isinstance(r, str) and r.upper() in _RECORD_TYPES_ALLOWLIST]
    resolver = dns.asyncresolver.Resolver()
    resolver.timeout = 4.0
    resolver.lifetime = 8.0

    records: dict[str, list[str]] = {}
    ips: list[str] = []
    errors: list[str] = []

    for rtype in record_types:
        try:
            ans = await resolver.resolve(host, rtype)
            values = [r.to_text().strip() for r in ans]
            records[rtype] = values
            if rtype in ("A", "AAAA"):
                ips.extend(values)
        except (dns.asyncresolver.NXDOMAIN, dns.asyncresolver.NoAnswer):
            records[rtype] = []
        except Exception as exc:
            errors.append(f"{rtype}: {exc}")

    # DMARC check
    dmarc_records: list[str] = []
    try:
        ans = await resolver.resolve(f"_dmarc.{host}", "TXT")
        dmarc_records = [r.to_text().strip() for r in ans]
    except Exception:
        pass

    txt_joined = " ".join(records.get("TXT", [])).lower()
    has_spf = "v=spf1" in txt_joined
    has_dmarc = any("v=dmarc1" in r.lower() for r in dmarc_records)

    parsed = {
        "hostname": host,
        "records": records,
        "ip_addresses": list(dict.fromkeys(ips)),
        "dmarc_records": dmarc_records,
        "has_spf": has_spf,
        "has_dmarc": has_dmarc,
        "errors": errors,
    }
    return ToolExecutionResult(
        ok=True,
        status="completed",
        tool_id="dns_recon",
        target=host,
        argv_preview=f"dnspython resolve {host} ({','.join(record_types)})",
        stdout=json.dumps(parsed, indent=2),
        parsed=parsed,
        exit_code=0,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


async def _run_http_probe(
    target: str,
    scope_validator: ScopeValidator,
    params: dict[str, Any],
) -> ToolExecutionResult:
    t0 = time.monotonic()
    raw = target.strip()
    if raw.startswith(("http://", "https://")):
        start_urls = [raw]
    else:
        host = extract_host(raw)
        start_urls = [f"https://{host}", f"http://{host}"]

    max_redirects = max(0, min(int(params.get("max_redirects", 3)), 5))
    check_meta = bool(params.get("check_metadata_paths", True))

    resp: httpx.Response | None = None
    final_url = ""
    redirect_chain: list[dict[str, Any]] = []
    blocked_redirect = ""
    last_err = ""

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(12.0),
        follow_redirects=False,
        verify=True,
        headers={"User-Agent": "HackerGPT-Authorized-Assessment/1.0"},
    ) as client:
        for candidate_url in start_urls:
            current_url = candidate_url
            try:
                for _hop in range(max_redirects + 1):
                    ok_s, reason_s = scope_validator.validate_target(current_url, resolve_dns=False)
                    if not ok_s:
                        blocked_redirect = f"Blocked redirect to out-of-scope URL '{current_url}': {reason_s}"
                        break
                    r = await client.get(current_url)
                    if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                        nxt = urljoin(current_url, r.headers["location"])
                        redirect_chain.append({"from": current_url, "to": nxt, "status": r.status_code})
                        current_url = nxt
                        continue
                    resp = r
                    final_url = current_url
                    break
                if resp is not None or blocked_redirect:
                    break
            except httpx.HTTPError as exc:
                last_err = str(exc)
                continue

        if resp is None:
            return ToolExecutionResult(
                ok=False,
                status="blocked" if blocked_redirect else "failed",
                tool_id="http_probe",
                target=target,
                error_message=blocked_redirect or f"HTTP probe failed: {last_err}",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )

        headers_dict = {k.lower(): v for k, v in resp.headers.items()}
        set_cookies = resp.headers.get_list("set-cookie")
        body = resp.text[:150_000]
        title_match = re.search(r"<title[^>]*>(.*?)</title>", body, re.IGNORECASE | re.DOTALL)
        title = re.sub(r"\s+", " ", title_match.group(1)).strip()[:240] if title_match else ""

        security_headers = {
            "strict-transport-security": headers_dict.get("strict-transport-security"),
            "content-security-policy": headers_dict.get("content-security-policy"),
            "x-frame-options": headers_dict.get("x-frame-options"),
            "x-content-type-options": headers_dict.get("x-content-type-options"),
            "referrer-policy": headers_dict.get("referrer-policy"),
            "permissions-policy": headers_dict.get("permissions-policy"),
            "access-control-allow-origin": headers_dict.get("access-control-allow-origin"),
            "access-control-allow-credentials": headers_dict.get("access-control-allow-credentials"),
        }
        disclosure_headers = {
            k: headers_dict[k]
            for k in ("server", "x-powered-by", "x-aspnet-version", "x-runtime", "x-generator")
            if k in headers_dict
        }

        cookie_issues: list[dict[str, Any]] = []
        is_https = final_url.startswith("https://")
        for ck in set_cookies:
            name = ck.split("=", 1)[0].strip()
            ck_l = ck.lower()
            flags = {
                "secure": "secure" in ck_l,
                "httponly": "httponly" in ck_l,
                "samesite": "samesite=" in ck_l,
            }
            missing = [k for k, v in flags.items() if not v and (k != "secure" or is_https)]
            if missing:
                cookie_issues.append({"name": name, "missing_flags": missing})

        technologies = fingerprint_technologies(headers_dict, body, set_cookies)

        exposed_endpoints: list[dict[str, Any]] = []
        if check_meta:
            parsed_url = urlparse(final_url)
            origin = f"{parsed_url.scheme}://{parsed_url.netloc}"
            safe_meta_paths = ("/robots.txt", "/sitemap.xml", "/.well-known/security.txt", "/openapi.json", "/swagger.json")
            for p in safe_meta_paths:
                probe_url = origin + p
                ok_p, _ = scope_validator.validate_target(probe_url, resolve_dns=False)
                if not ok_p:
                    continue
                try:
                    mr = await client.get(probe_url)
                    if mr.status_code == 200 and len(mr.content) > 0:
                        ctype = mr.headers.get("content-type", "")
                        exposed_endpoints.append(
                            {"path": p, "url": probe_url, "status": mr.status_code, "content_type": ctype, "size": len(mr.content)}
                        )
                except httpx.HTTPError:
                    continue

    parsed = {
        "final_url": final_url,
        "status_code": resp.status_code,
        "title": title,
        "is_https": is_https,
        "redirect_chain": redirect_chain,
        "blocked_redirect": blocked_redirect,
        "security_headers": security_headers,
        "disclosure_headers": disclosure_headers,
        "cookie_issues": cookie_issues,
        "technologies": technologies,
        "exposed_endpoints": exposed_endpoints,
        "all_headers_count": len(headers_dict),
    }
    return ToolExecutionResult(
        ok=True,
        status="completed",
        tool_id="http_probe",
        target=final_url,
        argv_preview=f"httpx.AsyncClient GET {final_url} (redirects scope-checked)",
        stdout=json.dumps(parsed, indent=2),
        parsed=parsed,
        exit_code=0,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _sync_tls_inspect(host: str, port: int) -> dict[str, Any]:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # Inspect certificate even when expired/self-signed
    with socket.create_connection((host, port), timeout=10) as raw_sock:
        with ctx.wrap_socket(raw_sock, server_hostname=host) as tls_sock:
            tls_version = tls_sock.version() or "unknown"
            cipher = tls_sock.cipher()
            der = tls_sock.getpeercert(binary_form=True)
    cert_info: dict[str, Any] = {}
    if der:
        cert = x509.load_der_x509_certificate(der)
        now = datetime.now(UTC)
        not_before = cert.not_valid_before_utc
        not_after = cert.not_valid_after_utc
        try:
            san_ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            sans = san_ext.value.get_values_for_type(x509.DNSName)
        except x509.ExtensionNotFound:
            sans = []
        days_left = (not_after - now).days
        cert_info = {
            "subject": cert.subject.rfc4514_string(),
            "issuer": cert.issuer.rfc4514_string(),
            "not_before": not_before.isoformat(),
            "not_after": not_after.isoformat(),
            "days_remaining": days_left,
            "expired": days_left < 0,
            "self_signed": cert.subject == cert.issuer,
            "sans": sans[:50],
            "serial_number": hex(cert.serial_number),
        }
    return {
        "hostname": host,
        "port": port,
        "tls_version": tls_version,
        "cipher_suite": cipher[0] if cipher else "unknown",
        "cipher_bits": cipher[2] if cipher else 0,
        "certificate": cert_info,
    }


async def _run_tls_inspect(target: str, params: dict[str, Any]) -> ToolExecutionResult:
    t0 = time.monotonic()
    host = extract_host(target)
    port = max(1, min(int(params.get("port", 443)), 65535))
    try:
        parsed = await asyncio.to_thread(_sync_tls_inspect, host, port)
        return ToolExecutionResult(
            ok=True,
            status="completed",
            tool_id="tls_inspect",
            target=f"{host}:{port}",
            argv_preview=f"ssl handshake {host}:{port}",
            stdout=json.dumps(parsed, indent=2),
            parsed=parsed,
            exit_code=0,
            duration_ms=int((time.monotonic() - t0) * 1000),
        )
    except Exception as exc:
        return ToolExecutionResult(
            ok=False,
            status="failed",
            tool_id="tls_inspect",
            target=f"{host}:{port}",
            error_message=f"TLS inspection failed: {exc}",
            duration_ms=int((time.monotonic() - t0) * 1000),
        )


class ToolExecutionService:
    """Centralized gatekeeper and executor for all HackerGPT tools."""

    async def execute(
        self,
        *,
        execution_id: str,
        tool_id: str,
        target: str,
        scope_validator: ScopeValidator,
        parameters: dict[str, Any] | None = None,
        approved: bool = False,
        assessment_id: str = "",
    ) -> ToolExecutionResult:
        settings = get_settings()
        params = parameters or {}
        spec = tool_registry.get_spec(tool_id)
        if spec is None:
            return ToolExecutionResult(
                ok=False,
                status="blocked",
                tool_id=tool_id,
                target=target,
                error_message=f"Tool '{tool_id}' is not in the allowlisted tool registry.",
            )

        # Enforce approval gate for active/intrusive tools
        if spec.requires_approval and not approved:
            return ToolExecutionResult(
                ok=False,
                status="blocked",
                tool_id=tool_id,
                target=target,
                error_message=f"Tool '{tool_id}' ({spec.risk_level}) requires explicit human approval before execution.",
            )

        # Validate ports if specified
        ports_to_check: list[int] | None = None
        if isinstance(params.get("ports"), str) and params["ports"].strip():
            try:
                ports_to_check = _validate_ports_expr(params["ports"].strip())
            except ValueError as exc:
                return ToolExecutionResult(
                    ok=False,
                    status="blocked",
                    tool_id=tool_id,
                    target=target,
                    error_message=str(exc),
                )

        # Validate scope + authorization + SSRF policy
        require_active = spec.risk_level in ("active", "intrusive")
        ok_scope, scope_reason = scope_validator.validate_target(
            target,
            resolve_dns=False,
            require_active=require_active,
            ports=ports_to_check,
        )
        if not ok_scope:
            return ToolExecutionResult(
                ok=False,
                status="blocked",
                tool_id=tool_id,
                target=target,
                error_message=f"Scope validation blocked execution: {scope_reason}",
            )

        # Rate limit per target
        host_key = extract_host(target)
        limit = min(scope_validator.ctx.max_requests_per_min, settings.MAX_REQUESTS_PER_TARGET_PER_MIN)
        allowed, retry_after = await rate_limiter.check(f"target:{host_key}", limit=max(1, limit), window_seconds=60)
        if not allowed:
            return ToolExecutionResult(
                ok=False,
                status="blocked",
                tool_id=tool_id,
                target=target,
                error_message=f"Per-target rate limit reached. Retry after {retry_after}s.",
            )

        # Built-in Python tools
        if spec.tool_id == "dns_recon":
            res = await _run_dns_recon(target, params)
        elif spec.tool_id == "http_probe":
            res = await _run_http_probe(target, scope_validator, params)
        elif spec.tool_id == "tls_inspect":
            res = await _run_tls_inspect(target, params)
        else:
            res = await self._run_cli_tool(execution_id, spec, target, params)

        # Persist raw output artifact if stdout exists
        if res.stdout:
            try:
                storage = get_storage()
                key = f"assessments/{assessment_id or 'adhoc'}/tools/{tool_id}_{execution_id}.log"
                meta = storage.put_bytes(key, res.stdout.encode("utf-8", errors="replace"), "text/plain")
                res.parsed.setdefault("_artifact", meta)
            except Exception:
                pass
        return res

    async def _run_cli_tool(
        self,
        execution_id: str,
        spec: ToolSpec,
        target: str,
        params: dict[str, Any],
    ) -> ToolExecutionResult:
        settings = get_settings()
        avail = tool_registry.probe_tool(spec.tool_id)
        if not avail.installed or not avail.binary_path:
            return ToolExecutionResult(
                ok=False,
                status="unavailable",
                tool_id=spec.tool_id,
                target=target,
                error_message=avail.status_detail,
            )

        timeout_s = min(spec.timeout_seconds, settings.MAX_TOOL_TIMEOUT_SECONDS)
        try:
            argv = build_safe_argv(spec, avail.binary_path, target, params, timeout_s)
        except ValueError as exc:
            return ToolExecutionResult(
                ok=False,
                status="blocked",
                tool_id=spec.tool_id,
                target=target,
                error_message=str(exc),
            )

        argv_preview = " ".join(shlex.quote(a) for a in argv)
        t0 = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.DEVNULL,
                env={"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/tmp"},
                preexec_fn=lambda: _apply_rlimits(timeout_s, spec.max_memory_mb),
            )
            _ACTIVE_PROCS[execution_id] = proc
            try:
                stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
            except TimeoutError:
                cancel_active_process(execution_id)
                await proc.wait()
                return ToolExecutionResult(
                    ok=False,
                    status="timed_out",
                    tool_id=spec.tool_id,
                    target=target,
                    argv_preview=argv_preview,
                    error_message=f"Tool execution timed out after {timeout_s}s.",
                    duration_ms=int((time.monotonic() - t0) * 1000),
                )
            stdout_text = stdout_b.decode("utf-8", errors="replace")[:500_000]
            stderr_text = stderr_b.decode("utf-8", errors="replace")[:100_000]
            exit_code = proc.returncode or 0
            parsed = _parse_cli_output(spec.tool_id, stdout_text) if stdout_text else {}
            ok = exit_code == 0 or (bool(stdout_text) and spec.tool_id in ("nikto",))
            return ToolExecutionResult(
                ok=ok,
                status="completed" if ok else "failed",
                tool_id=spec.tool_id,
                target=target,
                argv_preview=argv_preview,
                stdout=stdout_text,
                stderr=stderr_text,
                parsed=parsed,
                exit_code=exit_code,
                duration_ms=int((time.monotonic() - t0) * 1000),
                error_message="" if ok else (stderr_text[:400] or f"Exited with code {exit_code}"),
            )
        except Exception as exc:
            return ToolExecutionResult(
                ok=False,
                status="failed",
                tool_id=spec.tool_id,
                target=target,
                argv_preview=argv_preview,
                error_message=f"Execution error: {exc}",
                duration_ms=int((time.monotonic() - t0) * 1000),
            )
        finally:
            _ACTIVE_PROCS.pop(execution_id, None)


tool_executor = ToolExecutionService()
