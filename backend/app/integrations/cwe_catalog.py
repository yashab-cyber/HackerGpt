"""Curated MITRE CWE reference catalog used for intelligence enrichment and knowledge base search."""

CWE_CATALOG: dict[str, dict] = {
    "CWE-16": {
        "id": "CWE-16",
        "name": "Configuration",
        "summary": "Weaknesses resulting from insecure default or missing security configurations.",
        "remediation": "Harden server, framework, and HTTP security header configurations according to CIS/OWASP baselines.",
        "tags": ["configuration", "headers", "hardening"],
    },
    "CWE-200": {
        "id": "CWE-200",
        "name": "Exposure of Sensitive Information to an Unauthorized Actor",
        "summary": "Application exposes metadata, banners, stack traces, or internal details to unauthorized parties.",
        "remediation": "Suppress version banners (Server, X-Powered-By), restrict exposed API schemas in production, and disable debug output.",
        "tags": ["disclosure", "banners", "openapi"],
    },
    "CWE-295": {
        "id": "CWE-295",
        "name": "Improper Certificate Validation",
        "summary": "TLS certificate is expired, self-signed, untrusted, or misconfigured for the requested hostname.",
        "remediation": "Deploy valid CA-signed certificates matching the target SANs and automate renewal before expiration.",
        "tags": ["tls", "certificate", "ssl"],
    },
    "CWE-311": {
        "id": "CWE-311",
        "name": "Missing Encryption of Sensitive Data",
        "summary": "Sensitive traffic or endpoints are accessible over unencrypted HTTP without HSTS enforcement.",
        "remediation": "Redirect all HTTP traffic to HTTPS and configure Strict-Transport-Security with an appropriate max-age.",
        "tags": ["tls", "hsts", "encryption"],
    },
    "CWE-326": {
        "id": "CWE-326",
        "name": "Inadequate Encryption Strength",
        "summary": "Outdated TLS protocol version (TLS 1.0/1.1) or weak cipher suite negotiated.",
        "remediation": "Disable TLS 1.0/1.1 and weak ciphers; enforce TLS 1.2+ (prefer TLS 1.3) with AEAD cipher suites.",
        "tags": ["tls", "cipher", "crypto"],
    },
    "CWE-352": {
        "id": "CWE-352",
        "name": "Cross-Site Request Forgery (CSRF)",
        "summary": "Missing SameSite cookie attributes or anti-CSRF controls can allow unintended cross-site state changes.",
        "remediation": "Set SameSite=Lax or Strict on session cookies and validate CSRF tokens on state-changing requests.",
        "tags": ["cookies", "csrf", "web"],
    },
    "CWE-614": {
        "id": "CWE-614",
        "name": "Sensitive Cookie in HTTPS Session Without 'Secure' Attribute",
        "summary": "Cookies without the Secure flag may be sent over plaintext HTTP connections.",
        "remediation": "Set the Secure flag on all cookies issued by HTTPS applications.",
        "tags": ["cookies", "https", "session"],
    },
    "CWE-693": {
        "id": "CWE-693",
        "name": "Protection Mechanism Failure",
        "summary": "Missing browser security defenses such as Content-Security-Policy, X-Content-Type-Options, or Referrer-Policy.",
        "remediation": "Implement CSP, X-Content-Type-Options: nosniff, Referrer-Policy, and Permissions-Policy headers.",
        "tags": ["headers", "csp", "defense-in-depth"],
    },
    "CWE-79": {
        "id": "CWE-79",
        "name": "Improper Neutralization of Input During Web Page Generation (XSS)",
        "summary": "Weak CSP or missing output encoding increases risk of client-side script injection.",
        "remediation": "Use contextual output encoding, strict Content-Security-Policy headers, and framework auto-escaping.",
        "tags": ["xss", "csp", "web"],
    },
    "CWE-942": {
        "id": "CWE-942",
        "name": "Permissive Cross-domain Policy with Untrusted Domains",
        "summary": "Overly broad CORS configuration (e.g., wildcard Access-Control-Allow-Origin with credentials).",
        "remediation": "Restrict Access-Control-Allow-Origin to explicit trusted origins and avoid combining wildcards with credentials.",
        "tags": ["cors", "api", "web"],
    },
    "CWE-1004": {
        "id": "CWE-1004",
        "name": "Sensitive Cookie Without 'HttpOnly' Flag",
        "summary": "Cookies lacking HttpOnly can be accessed from client-side scripts.",
        "remediation": "Mark session and authentication cookies with the HttpOnly attribute.",
        "tags": ["cookies", "session", "httponly"],
    },
    "CWE-1021": {
        "id": "CWE-1021",
        "name": "Improper Restriction of Rendered UI Layers or Frames (Clickjacking)",
        "summary": "Missing X-Frame-Options or CSP frame-ancestors allows embedding the application in untrusted iframes.",
        "remediation": "Set X-Frame-Options: DENY (or SAMEORIGIN) and CSP frame-ancestors 'none'.",
        "tags": ["headers", "clickjacking", "frames"],
    },
    "CWE-284": {
        "id": "CWE-284",
        "name": "Improper Access Control",
        "summary": "Exposed network management or database services increase unauthorized access risk.",
        "remediation": "Restrict administrative, database, and internal services behind VPNs, firewalls, or zero-trust access proxies.",
        "tags": ["network", "exposure", "access-control"],
    },
    "CWE-345": {
        "id": "CWE-345",
        "name": "Insufficient Verification of Data Authenticity",
        "summary": "Missing DNS email authentication records (SPF/DMARC) weakens domain spoofing resistance.",
        "remediation": "Publish accurate SPF (v=spf1) and enforcing DMARC (v=DMARC1; p=quarantine or reject) TXT records.",
        "tags": ["dns", "spf", "dmarc"],
    },
    "CWE-918": {
        "id": "CWE-918",
        "name": "Server-Side Request Forgery (SSRF)",
        "summary": "Application fetches attacker-controlled URLs without strict host allowlisting and egress controls.",
        "remediation": "Enforce URL scheme/host allowlists, block private and cloud metadata IP ranges, and isolate outbound traffic.",
        "tags": ["ssrf", "api", "network"],
    },
    "CWE-1104": {
        "id": "CWE-1104",
        "name": "Use of Unmaintained Third Party Components",
        "summary": "Running outdated software versions with known publicly disclosed CVEs.",
        "remediation": "Track software inventory against NVD and CISA KEV advisories and patch affected packages promptly.",
        "tags": ["cve", "patching", "supply-chain"],
    },
}


def get_cwe(cwe_id: str | None) -> dict | None:
    if not cwe_id:
        return None
    norm = cwe_id.strip().upper()
    if not norm.startswith("CWE-"):
        norm = f"CWE-{norm}"
    return CWE_CATALOG.get(norm)


def search_cwe(query: str = "") -> list[dict]:
    if not query.strip():
        return list(CWE_CATALOG.values())
    q = query.strip().lower()
    return [
        entry
        for entry in CWE_CATALOG.values()
        if q in entry["id"].lower()
        or q in entry["name"].lower()
        or q in entry["summary"].lower()
        or any(q in t for t in entry["tags"])
    ]
