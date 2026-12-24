#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "${BACKUP_DIR}"

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is not set." >&2
  exit 1
fi

OUT_FILE="${BACKUP_DIR}/hackergpt_${TIMESTAMP}.sql.gz"
pg_dump "${DATABASE_URL/+asyncpg/}" | gzip > "${OUT_FILE}"
echo "Backup written to ${OUT_FILE}"
