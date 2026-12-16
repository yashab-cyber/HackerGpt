# NovaDroid Backend REST & WebSocket API Reference

Base URL (local default): `http://localhost:8000` (Android emulator: `http://10.0.2.2:8000`)

If `NOVADROID_API_TOKEN` is set, include header:
`Authorization: Bearer <token>`

## Endpoints

### Health
- `GET /health` — Service status, active database backend (`sqlite` or `postgresql`), configured cloud providers, and privacy defaults.

### Hybrid AI Chat
- `POST /api/v1/chat` — Executes hybrid local/cloud routing with semantic RAG memory retrieval and action intent extraction.
- `GET /api/v1/chat/conversations` — Lists saved conversations.
- `GET /api/v1/chat/conversations/{conversation_id}/messages` — Retrieves message history with citations and proposed actions.

### Personal Memory & Knowledge Graph
- `POST /api/v1/memories` — Create a `short_term` or `long_term` memory; automatically embeds text and extracts Knowledge Graph entities.
- `GET /api/v1/memories?layer=&category=` — List memories.
- `POST /api/v1/memories/search` — Hybrid semantic cosine + lexical search with 1-hop Knowledge Graph neighbor links.
- `GET /api/v1/memories/graph` — Returns Knowledge Graph `nodes` and `edges`.
- `GET /api/v1/memories/export?format=json|markdown` — Exports all personal memories.
- `PATCH /api/v1/memories/{memory_id}` — Updates fields and re-computes embedding & graph links.
- `DELETE /api/v1/memories/{memory_id}` — Deletes a memory.

### Screen Intelligence (Consent-Gated)
- `POST /api/v1/screen/analyze` — Requires `consent_granted: true` (returns `403` otherwise). Supports `extracted_text`, Accessibility `ui_elements`, and optional `image_base64` OCR (`pytesseract`). Optionally saves results into long-term memory.
- `GET /api/v1/screen/history` — Lists previously analyzed screens.

### Android Automation Audit & Confirmation Gate
- `POST /api/v1/automation/execute` — Validates action risk policy; returns `403` if `risk_level` is `medium`, `high`, or `sensitive` and `confirmed_by_user` is `false`. Records audit entry.
- `GET /api/v1/automation/history` — Lists automation audit logs.

### AI Model Manager & Telemetry
- `GET /api/v1/models` — Lists local and cloud model registry.
- `POST /api/v1/models/switch` — Activates a local or cloud model (`{"model_id": "..."}`).
- `GET /api/v1/models/usage` — Returns request counts, local/cloud split, offline fallbacks, token totals, and average latency.

### Projects & Tasks
- `POST /api/v1/projects` / `GET /api/v1/projects` / `DELETE /api/v1/projects/{project_id}`
- `POST /api/v1/projects/{project_id}/tasks` / `PATCH /api/v1/projects/tasks/{task_id}`

### System Dashboard & Data Wipe
- `GET /api/v1/system/dashboard` — Entity counts and recent AI telemetry events.
- `POST /api/v1/system/wipe` — Requires `{"confirm_phrase": "DELETE_ALL_NOVADROID_DATA"}`; deletes all user data across tables.

### Real-Time WebSocket
- `WS /ws/assistant` (pass `?token=<token>` if `NOVADROID_API_TOKEN` is enabled)
  - Send `{"type": "ping"}` -> receives `{"event": "pong", "data": {"ok": true}}`
  - Send `{"type": "chat", "payload": { ...ChatRequest... }}` -> streams `chat_chunk` events followed by `chat_done`.
