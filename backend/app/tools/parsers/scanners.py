import json
import re
import xml.etree.ElementTree as ET
from typing import Any


def parse_nmap_xml(xml_text: str) -> dict[str, Any]:
    """Parse Nmap XML safely, rejecting DTD/ENTITY declarations."""
    if not xml_text or not xml_text.strip():
        return {"hosts": [], "services": [], "parse_warning": "Empty XML output."}
    upper = xml_text[:4096].upper()
    if "<!ENTITY" in upper:
        raise ValueError("Refusing to parse XML containing ENTITY declarations.")
    # Remove harmless <!DOCTYPE nmaprun> declaration only if no ENTITY exists
    cleaned = re.sub(r"<!DOCTYPE[^>]*>", "", xml_text, count=1, flags=re.IGNORECASE)
    root = ET.fromstring(cleaned)

    hosts: list[dict[str, Any]] = []
    services: list[dict[str, Any]] = []

    for host_el in root.findall("host"):
        status_el = host_el.find("status")
        state = status_el.attrib.get("state", "unknown") if status_el is not None else "unknown"
        addresses = [
            {"addr": a.attrib.get("addr", ""), "addrtype": a.attrib.get("addrtype", "")}
            for a in host_el.findall("address")
        ]
        primary_ip = next((a["addr"] for a in addresses if a["addrtype"] in ("ipv4", "ipv6")), "")
        hostnames = [
            hn.attrib.get("name", "")
            for hn in host_el.findall("./hostnames/hostname")
            if hn.attrib.get("name")
        ]
        host_ports: list[dict[str, Any]] = []
        for port_el in host_el.findall("./ports/port"):
            port_id = int(port_el.attrib.get("portid", "0"))
            protocol = port_el.attrib.get("protocol", "tcp")
            p_state_el = port_el.find("state")
            p_state = p_state_el.attrib.get("state", "unknown") if p_state_el is not None else "unknown"
            svc_el = port_el.find("service")
            svc_name = svc_el.attrib.get("name", "unknown") if svc_el is not None else "unknown"
            product = svc_el.attrib.get("product", "") if svc_el is not None else ""
            version = svc_el.attrib.get("version", "") if svc_el is not None else ""
            extrainfo = svc_el.attrib.get("extrainfo", "") if svc_el is not None else ""
            svc_item = {
                "ip_address": primary_ip,
                "port": port_id,
                "protocol": protocol,
                "state": p_state,
                "service_name": svc_name,
                "product": product,
                "version": version,
                "banner": " ".join(x for x in (product, version, extrainfo) if x).strip(),
            }
            host_ports.append(svc_item)
            if p_state == "open":
                services.append(svc_item)
        hosts.append(
            {
                "ip": primary_ip,
                "state": state,
                "hostnames": hostnames,
                "ports": host_ports,
            }
        )

    return {"hosts": hosts, "services": services}


def parse_masscan_json(raw_text: str) -> dict[str, Any]:
    services: list[dict[str, Any]] = []
    text = raw_text.strip()
    if not text:
        return {"services": []}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Handle comma-separated lines from masscan output
        records = []
        for line in text.splitlines():
            s = line.strip().rstrip(",")
            if s.startswith("{") and s.endswith("}"):
                try:
                    records.append(json.loads(s))
                except json.JSONDecodeError:
                    continue
        data = records
    if not isinstance(data, list):
        return {"services": []}
    for row in data:
        ip = str(row.get("ip", ""))
        for p in row.get("ports", []):
            services.append(
                {
                    "ip_address": ip,
                    "port": int(p.get("port", 0)),
                    "protocol": str(p.get("proto", "tcp")),
                    "state": str(p.get("status", "open")),
                    "service_name": "unknown",
                    "product": "",
                    "version": "",
                    "banner": "",
                }
            )
    return {"services": services}


def parse_nikto_output(raw_text: str) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    stripped = raw_text.strip()
    if not stripped:
        return {"findings": []}
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(stripped)
            items = data.get("vulnerabilities", []) if isinstance(data, dict) else []
            for item in items:
                if isinstance(item, dict):
                    findings.append(
                        {
                            "id": str(item.get("id", "")),
                            "method": str(item.get("method", "GET")),
                            "url": str(item.get("url", "/")),
                            "msg": str(item.get("msg", "")).strip(),
                        }
                    )
            return {"findings": findings}
        except json.JSONDecodeError:
            pass

    for line in stripped.splitlines():
        if line.startswith("+ ") and not line.startswith("+ Target "):
            msg = line[2:].strip()
            if msg and not msg.startswith(("Start Time:", "End Time:", "Server:", "1 host(s) tested")):
                findings.append({"id": "", "method": "GET", "url": "/", "msg": msg})
    return {"findings": findings}


def parse_nuclei_jsonl(raw_text: str) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        info = row.get("info") or {}
        findings.append(
            {
                "template_id": row.get("template-id", ""),
                "name": info.get("name", row.get("template-id", "Nuclei finding")),
                "severity": str(info.get("severity", "info")).lower(),
                "description": info.get("description", ""),
                "matched_at": row.get("matched-at", row.get("host", "")),
                "references": info.get("reference") or [],
            }
        )
    return {"findings": findings}


def parse_line_domains(raw_text: str) -> dict[str, Any]:
    domains: list[str] = []
    seen: set[str] = set()
    domain_re = re.compile(r"^[a-z0-9.-]+\.[a-z]{2,}$", re.IGNORECASE)
    for line in raw_text.splitlines():
        candidate = line.strip().lower().rstrip(".")
        if candidate and domain_re.match(candidate) and candidate not in seen:
            seen.add(candidate)
            domains.append(candidate)
    return {"subdomains": domains}


def parse_testssl_json(raw_text: str) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        return {"issues": []}
    rows = data if isinstance(data, list) else data.get("scanResult", [])
    for item in rows:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity", "OK")).upper()
        if sev not in ("OK", "INFO"):
            issues.append(
                {
                    "id": item.get("id", ""),
                    "severity": sev.lower(),
                    "finding": item.get("finding", ""),
                }
            )
    return {"issues": issues}


def fingerprint_technologies(
    headers: dict[str, str],
    html_body: str = "",
    cookies: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Wappalyzer-compatible heuristic fingerprinting from HTTP headers, cookies, and HTML."""
    lower_headers = {k.lower(): v for k, v in headers.items()}
    server = lower_headers.get("server", "")
    powered_by = lower_headers.get("x-powered-by", "")
    body_l = (html_body or "")[:100_000].lower()
    cookie_joined = " ".join(cookies or []).lower()

    found: dict[str, dict[str, Any]] = {}

    def add(name: str, category: str, version: str = "", confidence: int = 85, evidence: str = "") -> None:
        key = name.lower()
        if key not in found or confidence > found[key]["confidence"]:
            found[key] = {
                "name": name,
                "category": category,
                "version": version,
                "confidence": confidence,
                "evidence": evidence[:200],
            }

    header_rules = [
        ("server", r"nginx(?:/([\d.]+))?", "Nginx", "Web Server", 95),
        ("server", r"apache(?:/([\d.]+))?", "Apache HTTP Server", "Web Server", 95),
        ("server", r"cloudflare", "Cloudflare", "CDN / WAF", 95),
        ("server", r"caddy", "Caddy", "Web Server", 95),
        ("server", r"gunicorn(?:/([\d.]+))?", "Gunicorn", "WSGI Server", 90),
        ("server", r"uvicorn", "Uvicorn", "ASGI Server", 90),
        ("server", r"microsoft-iis(?:/([\d.]+))?", "Microsoft IIS", "Web Server", 95),
        ("server", r"openresty(?:/([\d.]+))?", "OpenResty", "Web Server", 90),
        ("x-powered-by", r"express", "Express.js", "Web Framework", 90),
        ("x-powered-by", r"php(?:/([\d.]+))?", "PHP", "Programming Language", 90),
        ("x-powered-by", r"next\.js(?:\s+([\d.]+))?", "Next.js", "Frontend Framework", 95),
        ("x-powered-by", r"asp\.net", "ASP.NET", "Web Framework", 90),
        ("x-powered-by", r"django", "Django", "Web Framework", 85),
    ]
    for hdr, pattern, tech, cat, conf in header_rules:
        val = lower_headers.get(hdr, "")
        if val:
            m = re.search(pattern, val, re.IGNORECASE)
            if m:
                ver = m.group(1) if m.lastindex else ""
                add(tech, cat, ver or "", conf, f"{hdr}: {val}")

    if "cf-ray" in lower_headers:
        add("Cloudflare", "CDN / WAF", "", 95, "cf-ray header present")
    if "x-amz-cf-id" in lower_headers:
        add("Amazon CloudFront", "CDN", "", 95, "x-amz-cf-id header present")
    if "x-vercel-id" in lower_headers:
        add("Vercel", "Hosting / Edge", "", 95, "x-vercel-id header present")
    if "x-nextjs-cache" in lower_headers or "x-next-cache-tags" in lower_headers:
        add("Next.js", "Frontend Framework", "", 90, "Next.js cache header present")
    if "x-drupal-cache" in lower_headers:
        add("Drupal", "CMS", "", 90, "x-drupal-cache header present")
    if server and "server" not in found:
        pass
    if powered_by and "x-powered-by" not in found:
        pass

    cookie_rules = [
        ("phpsessid", "PHP", "Programming Language", 80),
        ("jsessionid", "Java Servlet", "Backend Runtime", 80),
        ("csrftoken", "Django", "Web Framework", 65),
        ("asp.net_sessionid", "ASP.NET", "Web Framework", 85),
        ("_rails_session", "Ruby on Rails", "Web Framework", 80),
        ("wordpress_", "WordPress", "CMS", 85),
    ]
    for needle, tech, cat, conf in cookie_rules:
        if needle in cookie_joined:
            add(tech, cat, "", conf, f"Cookie matches '{needle}'")

    body_rules = [
        ("__next_data__", "Next.js", "Frontend Framework", 90, "__NEXT_DATA__ script"),
        ("/_next/static/", "Next.js", "Frontend Framework", 85, "/_next/static/ assets"),
        ("wp-content/", "WordPress", "CMS", 90, "wp-content/ path"),
        ("data-reactroot", "React", "JavaScript Library", 85, "data-reactroot attribute"),
        ("__nuxt__", "Nuxt.js", "Frontend Framework", 90, "__NUXT__ state"),
        ("ng-version=", "Angular", "Frontend Framework", 90, "ng-version attribute"),
        ("data-v-", "Vue.js", "JavaScript Framework", 75, "data-v- scoped CSS"),
        ("swagger-ui", "Swagger UI", "API Documentation", 90, "swagger-ui marker"),
        ("graphql", "GraphQL", "API", 60, "graphql reference"),
        ("jquery", "jQuery", "JavaScript Library", 75, "jquery reference"),
        ("bootstrap", "Bootstrap", "CSS Framework", 70, "bootstrap reference"),
        ("tailwindcss", "Tailwind CSS", "CSS Framework", 70, "tailwindcss marker"),
    ]
    for needle, tech, cat, conf, ev in body_rules:
        if needle in body_l:
            add(tech, cat, "", conf, ev)

    meta_gen = re.search(
        r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)["\']',
        html_body or "",
        re.IGNORECASE,
    )
    if meta_gen:
        gen_val = meta_gen.group(1).strip()[:120]
        add(gen_val.split()[0], "Generator / CMS", "", 90, f"meta generator: {gen_val}")

    return list(found.values())
