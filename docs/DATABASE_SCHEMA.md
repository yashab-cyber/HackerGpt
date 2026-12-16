# NovaDroid Database Schema Reference

NovaDroid uses dual-mirrored schemas:
1. **On-Device Android Room SQLite (`android/database/.../Entities.kt`)**
2. **Backend PostgreSQL / SQLite (`backend/app/db/schema.sql` & `backend/app/db/models.py`)**

## Tables

- `memories`: Stores `short_term` (24h TTL) and `long_term` memories with importance weight, pin flag, optional AES-256 encryption marker, consent flag, tags JSON, and 128-dim semantic embedding vector.
- `knowledge_nodes` & `knowledge_edges`: Entity nodes (`person`, `project`, `topic`, `url`) linked by weighted relations (`involves`, `part_of`, `related_to`).
- `chat_messages` (and backend `conversations`): Persists user/assistant turns with `model_used`, `route_target`, `memory_citations`, `proposed_actions`, `latency_ms`, and `tokens_used`.
- `screen_snapshots` / `screen_analyses`: Consent-verified captures storing app package/label, screen classification, extracted OCR text, UI elements, summary, important items, and optional linked `saved_memory_id`.
- `projects` & `project_tasks`: Project tracking with priority levels, completion states, due timestamps, and WorkManager reminder flags.
- `audit_logs` / `automation_audit_logs`: Auditable record of AI routing decisions, screen analyses, and device automation executions with `risk_level` and `confirmed_by_user`.
- `usage_metrics` / `usage_telemetry`: Token consumption, provider, model ID, latency, and offline fallback indicators.
- `local_models` / `model_registry`: Local GGUF and cloud model catalog tracking download state, local file path, SHA-256 verification hash, and active selection.
