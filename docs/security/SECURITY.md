# HackerGPT Security Architecture

## Security Controls

1. **Authentication & Authorization**: bcrypt password hashing, JWT access/refresh tokens with server-side `token_version` revocation, RFC 6238 TOTP MFA, hashed scoped API keys (`SHA-256`), and role-based access control (`owner`, `admin`, `analyst`, `viewer`).
2. **Multi-Tenant Isolation**: All queries filter strictly by `organization_id`. Cross-tenant IDs return `404` or `403`.
3. **Secrets Protection**: Integration API keys and MFA TOTP secrets are encrypted with Fernet at rest. Secrets are never returned to the frontend (only masked indicators and `configured: true/false`).
4. **Scope & SSRF Enforcement**:
   - Assessments require `authorization_confirmed = true` and an explicit attestation statement before validation or execution.
   - `ScopeValidator` checks exact hostnames, dot-bounded wildcards (`*.example.com`), CIDRs, and exclusions (exclusions always win).
   - Cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`, etc.) are unconditionally blocked.
   - Private/loopback/link-local ranges are blocked unless `ALLOW_LOCAL_TARGETS=true` AND explicitly enabled on an authorized lab scope.
   - HTTP redirect hops are validated individually against scope before following.
5. **Safe Tool Execution**:
   - No `shell=True`, no arbitrary AI-generated shell strings, no shell metacharacters.
   - Strict Pydantic input schemas validate targets, ports, rates, and timeouts.
   - Allowlisted executable paths probed with version/banner validation (e.g., distinguishing ProjectDiscovery `httpx` from Python `httpx` CLI).
   - Process groups run with CPU/RAM/FD `RLIMIT`s and strict timeouts; emergency cancel sends `SIGKILL` to the process group.
   - Active/intrusive tools require approved `ApprovalRequest` records.
6. **Non-Destructive Validation & AI Safety**:
   - Validation Agent never executes exploit payloads, modifies target data, accesses unrelated accounts, or establishes persistence.
   - Untrusted tool outputs are wrapped in boundary delimiters to defend against prompt injection.
   - All LLM tool proposals are independently re-validated before execution.
7. **HTTP Hardening & Audit Trail**: Security headers (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`), sliding-window rate limiting, and immutable audit logs for security-sensitive actions.
