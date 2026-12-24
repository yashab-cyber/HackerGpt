# HackerGPT Architecture

## System Overview

```
Browser (Next.js App Router)
    │ HTTPS / WSS
Nginx Reverse Proxy (rate limits, security headers)
    ├── /api/v1/*    ──▶ FastAPI Backend (RBAC, ScopeValidator, Orchestrator, LLM Layer)
    ├── /api/v1/ws/* ──▶ WebSocket Event Hub (live execution streaming)
    └── /*           ──▶ Next.js Server
                              │
             ┌────────────────┼────────────────┐
             ▼                ▼                ▼
        PostgreSQL          Redis         Artifact Storage
       (27 entities)   (queue + cache)    (Local / S3)
                              │
                              ▼
                  Isolated Celery Worker
             (allowlisted non-root tools only,
              no shell=True, CPU/RAM/time caps)
```

## 9-Stage Assessment State Machine

1. `initialized` — Project & assessment created; target and authorization statement captured.
2. `scope_validated` — `ScopeValidator` verifies authorization attestation, domain/CIDR allowlist, exclusions, and SSRF policy.
3. `reconnaissance` — Passive DNS, HTTP probing, TLS inspection, technology fingerprinting, and optional passive subdomain tools.
4. `planning` — AI/deterministic planner reviews asset inventory, selects appropriate tools, explains rationale, and queues active/intrusive steps for approval.
5. `awaiting_approval` — Execution pauses until an authorized operator approves or rejects proposed active checks.
6. `security_testing` — Approved tools run via `ToolExecutionService` with timeouts, resource caps, audit logs, and cancellation hooks.
7. `ai_analysis` — Normalizes scanner outputs, correlates duplicates, maps CWE/CVE/KEV, computes CVSS v3.1 base scores, and flags false-positive candidates.
8. `safe_validation` — Strictly non-destructive re-verification of headers, cookies, TLS posture, and exposed metadata; ambiguous items are marked `manual_review_required`.
9. `reporting` — Produces executive summary, technical details, severity distribution, evidence chains, and remediation guidance (PDF, HTML, JSON, CSV).
10. `remediation_tracking` — Tracks finding lifecycle (`open`, `acknowledged`, `fixed`, `retest_required`, `accepted_risk`) and historical comparisons.

Interrupted tasks are marked `interrupted` during startup recovery and are never blindly retried if intrusive.

## Multi-Tenant Data Model

Every domain entity carries `organization_id` (directly or via foreign-key hierarchy) with UUID primary keys, UTC timestamps, indexes, and soft deletion where appropriate. Integration configs and MFA TOTP seeds are encrypted at rest using Fernet derived from `ENCRYPTION_KEY` (or HKDF of `SECRET_KEY`).

## AI Honesty & Prompt-Injection Defense

- When no LLM API key is configured, the API reports `provider_status: "unconfigured"` and executes transparent deterministic logic explicitly labeled as non-LLM output.
- All untrusted external text (HTTP headers, bodies, scanner stdout, DNS TXT records) is isolated inside explicit untrusted-data boundary markers and sanitized before prompt inclusion.
- Every AI-proposed tool invocation is re-parsed into a strict Pydantic input schema and independently validated against scope, allowlist, risk tier, and approval state before execution.
