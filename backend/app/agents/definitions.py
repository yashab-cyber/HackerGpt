AGENT_DEFINITIONS: list[dict[str, str]] = [
    {
        "agent_key": "recon_agent",
        "name": "Reconnaissance Agent",
        "role": "Passive Discovery & Fingerprinting",
        "description": "Collects passive DNS records, HTTP headers, TLS metadata, technology fingerprints, and optional passive subdomains within authorized scope.",
    },
    {
        "agent_key": "web_agent",
        "name": "Web Security Assessment Agent",
        "role": "Web & API Configuration Assessment",
        "description": "Inspects security headers, cookie flags, CORS policy, information disclosure, exposed API schemas, TLS posture, and optional approved scanners.",
    },
    {
        "agent_key": "network_agent",
        "name": "Network Security Assessment Agent",
        "role": "Service Discovery & Exposure Mapping",
        "description": "Runs scope-validated, approval-gated Nmap/Masscan discovery and maps exposed services to risk assessments.",
    },
    {
        "agent_key": "intel_agent",
        "name": "Vulnerability Intelligence Agent",
        "role": "CWE / CVE / KEV Correlation & CVSS",
        "description": "Correlates findings, deduplicates records, assigns CWE/CVSS v3.1 scores, checks CISA KEV status, and flags false-positive candidates.",
    },
    {
        "agent_key": "validation_agent",
        "name": "Validation Agent",
        "role": "Safe Non-Destructive Verification",
        "description": "Performs non-destructive header/TLS/config re-checks and separates confirmed findings from those requiring manual review.",
    },
    {
        "agent_key": "reporting_agent",
        "name": "Reporting Agent",
        "role": "Executive & Technical Reporting",
        "description": "Consolidates verified findings, evidence, metrics, and remediation guidance into PDF, HTML, JSON, and CSV deliverables.",
    },
]
