# HackerGPT API Reference

All endpoints are versioned under `/api/v1`. Interactive OpenAPI documentation is available at `/api/v1/docs` when `APP_ENV != production`.

## Authentication & Sessions

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Create organization + owner user, issue token pair |
| POST | `/auth/login` | Authenticate with email/password (+ optional TOTP code) |
| POST | `/auth/refresh` | Rotate refresh token |
| POST | `/auth/logout` | Revoke active tokens (bumps token version) |
| GET | `/auth/me` | Return authenticated user and organization |
| POST | `/auth/mfa/setup` | Generate encrypted TOTP secret and `otpauth://` URI |
| POST | `/auth/mfa/enable` | Verify code and enable MFA |
| POST | `/auth/mfa/disable` | Disable MFA after verification |
| GET/POST/DELETE | `/auth/api-keys` | Manage hashed API keys (`X-API-Key`) |

## Core Resources

- **Projects**: `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}`
- **Assessments**: `GET/POST /assessments`, `GET/DELETE /assessments/{id}`, `POST /assessments/{id}/validate-scope`, `POST /assessments/{id}/recon`, `POST /assessments/{id}/plan`, `POST /assessments/{id}/approve`, `POST /assessments/{id}/execute`, `POST /assessments/{id}/analyze`, `POST /assessments/{id}/validate-findings`, `POST /assessments/{id}/pause`, `POST /assessments/{id}/resume`, `POST /assessments/{id}/cancel`, `GET /assessments/{id}/compare/{other_id}`
- **Scopes & Targets**: `GET/PUT /assessments/{id}/scope`, `POST /assessments/{id}/targets`, `DELETE /assessments/{id}/targets/{target_id}`
- **Attack Surface**: `GET /assets`, `GET /assets/subdomains`, `GET /assets/ips`, `GET /assets/services`, `GET /assets/technologies`
- **Findings & Remediation**: `GET /findings`, `GET/PATCH /findings/{id}`, `POST /findings/{id}/validate`, `GET/POST/PATCH /findings/{id}/remediation`
- **AI Assistant**: `GET /ai/status`, `POST /ai/chat`, `GET/POST /ai/conversations`, `GET/DELETE /ai/conversations/{id}`
- **Security Tools**: `GET /tools`, `GET /tools/{id}`, `GET /tools/{id}/status`, `POST /tools/{id}/execute`
- **Reports**: `POST /reports`, `GET /reports`, `GET /reports/{id}`, `GET /reports/{id}/download`
- **Knowledge Base**: `GET /knowledge/cwe`, `GET /knowledge/search`, `POST /knowledge/sync-kev`, `GET /knowledge/cve/{cve_id}`
- **Integrations**: `GET /integrations`, `PUT /integrations/{provider}`, `POST /integrations/{provider}/test`
- **Dashboard & Audit**: `GET /dashboard/summary`, `GET /notifications`, `POST /notifications/{id}/read`, `GET /audit-logs`, `GET /health`, `GET /health/metrics`
- **WebSocket**: `WS /ws/assessments/{id}?token=...`
