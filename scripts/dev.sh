#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${ROOT_DIR}:${ROOT_DIR}/backend"
export DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///${ROOT_DIR}/hackergpt.db}"
export SECRET_KEY="${SECRET_KEY:-dev-only-secret-key-replace-in-production-9f8e7d6c5b4a}"

echo "[HackerGPT] Running database migrations..."
(cd "${ROOT_DIR}/backend" && alembic upgrade head)

echo "[HackerGPT] Starting backend on http://127.0.0.1:8000 ..."
(cd "${ROOT_DIR}/backend" && uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACK_PID=$!

echo "[HackerGPT] Starting frontend on http://127.0.0.1:3000 ..."
(cd "${ROOT_DIR}/frontend" && npm run dev) &
FRONT_PID=$!

trap 'kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true' EXIT INT TERM
wait
