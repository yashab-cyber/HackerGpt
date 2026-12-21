FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install only non-destructive assessment utilities available in Debian repos.
RUN apt-get update && apt-get install -y --no-install-recommends \
      nmap \
      ca-certificates \
      dnsutils \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system hackworker && useradd --system --gid hackworker --create-home hackworker

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --upgrade pip && pip install -r backend/requirements.txt

COPY backend/ ./backend/
COPY workers/ ./workers/

RUN mkdir -p /app/storage/artifacts && chown -R hackworker:hackworker /app/storage

USER hackworker
WORKDIR /app/backend

CMD ["celery", "-A", "app.core.celery_app.celery_app", "worker", "--loglevel=info", "--concurrency=2", "--without-gossip", "--without-mingle"]
