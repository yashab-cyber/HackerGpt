<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/yashab-cyber/HackerGpt/main/frontend/public/hackergpt-logo.png?v=3" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/yashab-cyber/HackerGpt/main/frontend/public/hackergpt-logo-light.png?v=3" />
  <img src="https://raw.githubusercontent.com/yashab-cyber/HackerGpt/main/frontend/public/hackergpt-logo.png?v=3" alt="HackerGPT Logo" width="220" />
</picture>

# HackerGPT

### Authorized AI-Powered Security Assessment & Vulnerability Management Platform

**CA:** Soon available

![Version](https://img.shields.io/badge/Version-v2.0.0-22ff88?style=flat-square&labelColor=0c1117)
[![Website](https://img.shields.io/badge/Website-yashab--cyber.github.io%2FHackerGpt-22ff88?style=flat-square&labelColor=0c1117)](https://yashab-cyber.github.io/HackerGpt/)
![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.12%2B-10b981?style=flat-square&labelColor=0c1117)
![Frontend](https://img.shields.io/badge/Frontend-Next.js%2015%20%7C%20TypeScript-38bdf8?style=flat-square&labelColor=0c1117)
![Database](https://img.shields.io/badge/DB-PostgreSQL%20%7C%20SQLite-60a5fa?style=flat-square&labelColor=0c1117)
![License](https://img.shields.io/badge/License-MIT-e2e8f0?style=flat-square&labelColor=0c1117)

**[Live Website](https://yashab-cyber.github.io/HackerGpt/) · [Release v2.0.0](https://github.com/yashab-cyber/HackerGpt/releases/tag/v2.0.0) · [Architecture](docs/architecture/ARCHITECTURE.md) · [API Reference](docs/api/API.md) · [Deployment Guide](docs/deployment/DEPLOYMENT.md) · [Security Model](docs/security/SECURITY.md) · [Changelog](CHANGELOG.md)**

</div>

---

> **Authorized Use Only:** HackerGPT is built strictly for authorized security assessments, defensive AppSec reviews, bug bounty programs, and controlled lab environments. It enforces explicit authorization attestation, strict scope allowlists, SSRF/metadata blocking, human approval gates for active testing, non-destructive validation defaults, and full audit logging. Do not run HackerGPT against any system without explicit written permission.

---

## Overview

HackerGPT combines a dark-first Next.js security operations dashboard, a multi-tenant FastAPI backend with RBAC and TOTP MFA, a provider-independent AI agent orchestrator, an allowlisted security tool execution framework, vulnerability intelligence integrations (NIST NVD, CISA KEV, MITRE CWE, CVSS v3.1), safe non-destructive validation, and multi-format reporting (PDF, HTML, JSON, CSV).

Key design principles:
- **Real integrations, zero fake data:** Dashboard KPIs, assets, findings, evidence, and reports come directly from PostgreSQL/SQLite. Missing scanner binaries or unconfigured LLM API keys are reported accurately instead of simulated.
- **No arbitrary shell execution:** AI outputs never become shell commands. Every tool uses a strict allowlist, structured input validation, `create_subprocess_exec` (never `shell=True`), process resource limits, timeouts, and cancellation hooks.
- **Defense in depth against prompt injection:** External responses, headers, and scanner output are isolated inside `<untrusted_data>` delimiters before entering any LLM prompt, and all tool invocations are independently re-validated against scope and risk tier.

---

## Architecture

```text
Browser (Next.js 15 App Router · TypeScript · Tailwind v4 · TanStack Query · Zustand · Recharts)
        │  HTTP / WebSocket
Nginx Reverse Proxy (rate limits · security headers · CSP)
        ├── /api/v1/*    ──▶ FastAPI Backend (Auth · RBAC · ScopeValidator · Orchestrator · LLM Layer)
        ├── /api/v1/ws/* ──▶ WebSocket Event Hub (live execution streaming)
        └── /*           ──▶ Next.js Standalone Server
                                     │
                 ┌───────────────────┼───────────────────┐
                 ▼                   ▼                   ▼
       PostgreSQL / SQLite         Redis          Artifact Storage
          (28 tables)        (queue & cache)       (Local / S3)
                                     │
                                     ▼
                         Isolated Celery Worker
                 (non-root · read-only fs · cap_drop ALL)
```

---

## Six Specialized Agents

| Agent | Responsibility |
|-------|----------------|
| **Reconnaissance Agent** | Passive DNS records (`A`/`AAAA`/`CNAME`/`MX`/`TXT`/`NS`/`SOA` + SPF/DMARC), HTTP probing, security header/cookie inspection, TLS certificate/SAN analysis, and Wappalyzer-compatible technology fingerprinting. |
| **Web Security Assessment Agent** | Evaluates security headers, CORS posture, cookie attributes, version disclosure headers, exposed API schemas (`/openapi.json`, `/swagger.json`), TLS weaknesses, and optional approval-gated web scanners (`nikto`, `nuclei`, `testssl.sh`, `owasp_zap`). |
| **Network Security Assessment Agent** | Runs scope-validated, approval-gated TCP connect service/version discovery (`nmap`) and rate-limited `masscan` (when explicitly authorized), mapping exposed sensitive ports to risk findings. |
| **Vulnerability Intelligence Agent** | Deduplicates findings by fingerprint, enriches MITRE CWE metadata, calculates exact FIRST.org CVSS v3.1 base scores, checks cached CISA KEV status, queries NIST NVD API 2.0, and synthesizes commentary (LLM when configured, or clearly labeled local deterministic engine). |
| **Safe Validation Agent** | Performs non-destructive re-verification of headers, disclosure banners, and TLS state against the live authorized target. Never sends exploit payloads, modifies target data, or auto-confirms ambiguous scanner hits (`manual_review_required`). |
| **Reporting Agent** | Compiles executive summaries, severity distributions, asset inventories, evidence chains, and remediation guidance into **PDF** (ReportLab), **HTML** (Jinja2 autoescaped), **JSON**, and **CSV**. |

---

## 9-Stage Assessment Workflow

1. **Initialized** — Project, assessment, target, intensity, and explicit authorization attestation recorded.
2. **Scope Validated** — Exact domain, dot-bounded wildcard, CIDR (`/24+` IPv4 / `/112+` IPv6), exclusion precedence, and SSRF checks verified.
3. **Reconnaissance** — Passive DNS, HTTP probe, TLS inspection, and technology fingerprinting populate the attack surface inventory.
4. **Planning** — Generates a structured step-by-step assessment plan with rationale and tool availability status.
5. **Awaiting Approval** — Active/intrusive steps pause until an authorized operator approves or rejects them.
6. **Security Testing** — Approved tools run with timeouts, resource limits, artifact persistence, and live WebSocket updates.
7. **AI Analysis** — Normalizes findings, enriches CWE/KEV intelligence, and summarizes prioritized risk.
8. **Safe Validation** — Re-verifies findings non-destructively and assigns validation/confidence status.
9. **Reporting & Remediation Tracking** — Exports PDF/HTML/JSON/CSV deliverables, tracks remediation tasks (`open`, `acknowledged`, `fixed`, `retest_required`, `accepted_risk`), and supports historical assessment comparisons.

Interrupted tasks are automatically marked `interrupted` on restart and are never blindly re-executed.

---

## Security Tool Registry

Every tool is probed live from the host environment (`GET /api/v1/tools?refresh=true`). Missing binaries are reported as `not_installed`, and non-matching binaries (for example, Python's `httpx` CLI vs. ProjectDiscovery `httpx`) are flagged as `wrong_binary`.

| Tool ID | Kind | Risk | Approval | Safe Defaults |
|---------|------|------|----------|---------------|
| `dns_recon` | Built-in Python (`dnspython`) | Passive | No | Read-only DNS + SPF/DMARC checks |
| `http_probe` | Built-in Python (`httpx`) | Low | No | GET only, scope-checked redirects, header/cookie/tech checks |
| `tls_inspect` | Built-in Python (`ssl` + `cryptography`) | Passive | No | Single standard TLS handshake & cert metadata |
| `subfinder` | CLI | Passive | No | `-silent` passive OSINT |
| `amass` | CLI | Passive | No | `enum -passive` only |
| `theharvester` | CLI | Passive | No | Passive public sources only |
| `pd_httpx` | CLI (ProjectDiscovery) | Low | No | Verified against `-version` banner |
| `testssl` | CLI | Low | No | JSON output, conservative checks |
| `nmap` | CLI | Active | **Yes** | `-sT -Pn -T3 --version-light -oX -` (safe XML parsing) |
| `nikto` | CLI | Active | **Yes** | `-Tuning 2` (misconfig/info), `-maxtime` capped |
| `nuclei` | CLI | Active | **Yes** | Non-destructive tags only; excludes `dos,exploit,intrusive,fuzz,bruteforce,rce` |
| `owasp_zap` | CLI | Active | **Yes** | Baseline passive checks only |
| `masscan` | CLI | Intrusive | **Yes** | Strictly rate-limited (`<= 500` pps) and CIDR-bounded |

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS v4, TanStack Query, Zustand, Recharts, Lucide React |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic, PyJWT, bcrypt, Cryptography (Fernet), ReportLab, Jinja2 |
| **AI & Intel** | OpenAI SDK, Anthropic SDK, OpenAI-compatible endpoints (Ollama/vLLM), NIST NVD API 2.0, CISA KEV catalog, MITRE CWE, CVSS v3.1 |
| **Data & Queue** | PostgreSQL 16 (production), SQLite via `aiosqlite` (local dev/tests), Redis 7, Celery, Local / S3-compatible object storage |
| **Infra & QA** | Docker, Docker Compose, Nginx, Prometheus alerts, GitHub Actions CI, pytest + pytest-asyncio + coverage, Ruff, Playwright |

---

## Quick Start

### Option 1: Docker Compose (Recommended for Production / VPS)

```bash
cp .env.example .env

# Generate strong secrets and place them in .env:
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

docker compose up -d --build
```

Services:
- **Dashboard:** `http://localhost`
- **API Docs (non-production):** `http://localhost/api/v1/docs`
- **Health Check:** `http://localhost/api/v1/health`

### Option 2: Local Development (No Docker Required)

```bash
# Backend
cd backend
pip install -r requirements.txt
export DATABASE_URL="sqlite+aiosqlite:///./hackergpt.db"
export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

Or run both together with `./scripts/dev.sh`.

---

## AI Provider Configuration

HackerGPT never hardcodes API keys. Configure providers via `.env` or encrypted per-organization settings under **Integrations**:

| Variable | Description |
|----------|-------------|
| `LLM_PROVIDER` | `openai`, `anthropic`, `openai_compatible`, or `none` |
| `LLM_MODEL` | Model identifier (e.g., `gpt-4o-mini`) |
| `LLM_BASE_URL` | Required for `openai_compatible` endpoints (e.g., `http://localhost:11434/v1`) |
| `OPENAI_API_KEY` | OpenAI API key |
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `NVD_API_KEY` | Optional NIST NVD API key for higher rate limits |

When no LLM key is configured, the UI honestly shows **LLM Unconfigured — Local Engine** and executes transparent deterministic logic backed by real database findings.

---

## Verification & Testing

```bash
# Backend lint & test suite
cd backend
ruff check app tests ../workers
pytest -v --cov=app --cov-report=term-missing

# Alembic migration check
DATABASE_URL="sqlite+aiosqlite:///./mig_check.db" alembic upgrade head && rm -f ./mig_check.db

# Frontend typecheck & production build
cd frontend
npx tsc --noEmit
npm run build
```

Verified on initial v2.0.0 release build:
- Alembic migration (`alembic upgrade head`): all 28 tables created cleanly on SQLite.
- `ruff check app tests ../workers`: all checks passed.
- `pytest`: **15/15 passed** (**70% coverage**), covering auth/MFA/API-keys/RBAC/multi-tenant isolation, scope/SSRF/metadata blocking, XXE rejection, scanner parsers, tool registry probing, allowlist/approval gates, prompt-injection guards, CVSS v3.1 reference vectors, encrypted secrets, and an end-to-end loopback assessment producing PDF/HTML/JSON/CSV reports.
- `next build` (`Next.js 15.5.31`): compiled cleanly, TypeScript valid, **15/15 routes** generated.

> **Environment note:** Docker Compose runtime, live PostgreSQL/Redis/Celery services, live external LLM/NVD/KEV API calls, and Playwright browser execution (`frontend/e2e/hackergpt.spec.ts`) were not executed in the local build environment without Docker/Redis/external keys.

---

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/            # Versioned /api/v1 REST routes & WebSocket endpoint
│   │   ├── agents/         # 6 specialized agents + context-aware AI assistant
│   │   ├── core/           # Config, DB, Fernet crypto, TOTP, JWT, storage, Celery
│   │   ├── integrations/   # LLM abstraction, NVD, CISA KEV, CWE, CVSS v3.1
│   │   ├── models/         # 28 SQLAlchemy 2.0 UUID multi-tenant models
│   │   ├── orchestrator/   # Persistent 9-stage state machine & WS event hub
│   │   ├── reporting/      # PDF, HTML, JSON, CSV report generator
│   │   ├── schemas/        # Pydantic v2 request/response contracts
│   │   ├── security/       # ScopeValidator, SSRF guard, prompt guard, RBAC, audit
│   │   └── tools/          # Live tool registry, safe executor, scanner parsers
│   ├── migrations/         # Alembic migrations
│   └── tests/              # pytest unit & integration test suite
├── frontend/
│   ├── app/                # Next.js 15 App Router pages (auth + 10 workspace routes)
│   ├── components/         # UI primitives & responsive SecOps app shell
│   ├── hooks/              # WebSocket live updates hook
│   ├── services/           # Typed API client with refresh rotation
│   ├── stores/             # Zustand auth state store
│   ├── types/              # Shared TypeScript interfaces
│   └── e2e/                # Playwright smoke tests
├── workers/                # Container sandbox config, normalizer, Celery tasks
├── infrastructure/         # Dockerfiles, Nginx config, Prometheus alerts
├── docs/                   # Architecture, API, Deployment, Security docs
├── scripts/                # Local dev & PostgreSQL backup scripts
├── docker-compose.yml
├── .env.example
└── LICENSE
```

---

## Security & Responsible Use

- Never scan infrastructure you do not own or lack explicit written permission to test.
- Review [docs/security/SECURITY.md](docs/security/SECURITY.md) for deployment hardening guidance (strong `SECRET_KEY`/`ENCRYPTION_KEY`, `APP_ENV=production`, `ALLOW_LOCAL_TARGETS=false`, TLS termination, and non-root isolated workers).
- Secrets are encrypted with Fernet at rest and masked/omitted from API responses. API keys are stored strictly as SHA-256 hashes.

## License

Licensed under the [MIT License](LICENSE).
