# HackerGPT Deployment Guide

## Prerequisites

- Docker Engine 24+ and Docker Compose v2+
- Minimum 2 vCPU, 4 GB RAM, 20 GB disk for VPS/cloud deployment
- TLS termination (Certbot / Caddy / cloud load balancer) placed in front of Nginx port 80

## Production Checklist

1. Copy `.env.example` to `.env`.
2. Generate strong secrets:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
3. Set `APP_ENV=production`, `ALLOW_LOCAL_TARGETS=false`, strong `POSTGRES_PASSWORD`, strict `CORS_ORIGINS`, and `FRONTEND_URL`.
4. Launch stack: `docker compose up -d --build`.
5. Confirm health: `curl -sf http://localhost/api/v1/health`.
6. Enable scheduled PostgreSQL backups via `scripts/backup_db.sh` and monitor `/api/v1/health/metrics` with Prometheus (`infrastructure/monitoring/prometheus.yml`).

## Worker Isolation

The `worker` container runs as non-root `hackworker`, drops all Linux capabilities (`cap_drop: [ALL]`), sets `no-new-privileges:true`, uses a read-only root filesystem with a `noexec,nosuid` `/tmp` tmpfs, and enforces CPU and memory limits. Never mount the Docker socket or host filesystem into scanning workers.

## Database Migrations

Migrations execute automatically in the backend container entrypoint (`alembic upgrade head`). For manual runs:

```bash
cd backend && alembic upgrade head
```

## Backup & Restore

```bash
DATABASE_URL="$POSTGRES_URL" ./scripts/backup_db.sh
gunzip -c backups/hackergpt_*.sql.gz | psql "$POSTGRES_URL_SYNC"
```
