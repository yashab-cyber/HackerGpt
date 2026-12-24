# Changelog

## v2.0.0 — HackerGPT Initial Release

Complete architectural pivot from NovaDroid to **HackerGPT**, an authorized AI-powered security assessment and vulnerability management platform.

### Highlights

- **Monorepo & Infrastructure:** Next.js 15 frontend, FastAPI backend, isolated Celery workers, PostgreSQL/SQLite support, Redis, Docker Compose, Nginx reverse proxy with security headers and rate limits, Prometheus alerts, and GitHub Actions CI.
- **Database & Migrations:** 28 UUID-keyed multi-tenant SQLAlchemy 2.0 tables with soft deletion, indexes, encrypted secrets at rest, and Alembic initial migration (`16eb55bdd7a6`).
- **Authentication & Authorization:** bcrypt (with SHA-256 pre-hash), JWT access/refresh token rotation and revocation, pure-stdlib RFC 6238 TOTP MFA, hashed scoped API keys (`hgpt_...`), RBAC (`owner`/`admin`/`analyst`/`viewer`), multi-tenant isolation, and immutable audit logs.
- **Scope & SSRF Enforcement:** Mandatory authorization attestation, exact/wildcard/CIDR allowlists, exclusion precedence, unconditional cloud metadata blocking, redirect-hop scope validation, and prompt-injection delimiters.
- **Tool Integration Framework:** Live host probing distinguishing incompatible binaries (e.g., Python `httpx` vs. ProjectDiscovery `httpx`), strict allowlisted `create_subprocess_exec` execution (no `shell=True`), resource limits, timeouts, cancellation, approval gates, built-in `dns_recon`/`http_probe`/`tls_inspect` modules, and safe scanner parsers (with XXE rejection).
- **Six Specialized Agents & Intelligence:** Reconnaissance, Web Assessment, Network Assessment, Vulnerability Intelligence (CWE, NVD 2.0, CISA KEV, exact CVSS v3.1 calculator), Safe Non-Destructive Validation, and Reporting agents, plus persistent 9-stage state machine and interrupted-task recovery.
- **AI Layer:** Provider-independent LLM abstraction (OpenAI, Anthropic, OpenAI-compatible) with honest unconfigured local deterministic engine mode and context-aware assistant separating tool execution cards from AI explanations.
- **Reporting & Remediation:** Verifiable PDF (ReportLab), HTML (Jinja2 autoescaped), JSON, and CSV exports, remediation task lifecycle tracking, and historical assessment comparisons.
- **Operations Dashboard:** 14 responsive Next.js routes including Dashboard, AI Assistant, Assessments, 10-tab Assessment Workspace with WebSocket streaming, Attack Surface, Vulnerabilities, Security Tools, Reports, Knowledge Base, Integrations, and Settings.

### Verification

- `alembic upgrade head`: 28 tables created cleanly on SQLite.
- `ruff check app tests ../workers`: passed.
- `pytest -v --cov=app`: 15/15 passed, 70% coverage.
- `npx tsc --noEmit && npm run build`: Next.js 15.5.31 production build passed (15/15 routes).
