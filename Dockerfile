# FFS Workbench production image (0.93.0, docs/DEPLOYMENT.md). Runs as an unprivileged user; the workspace lives in PostgreSQL
# (FFS_DATABASE_URL) or, without it, in a SQLite file on the /app/data volume.
FROM python:3.14-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
# Chromium prints the server-side PDFs (backend/pdf.py); the fonts keep report pagination stable.
RUN apt-get update \
 && apt-get install -y --no-install-recommends chromium fonts-dejavu-core fonts-liberation \
 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install -r requirements.txt && useradd --uid 10001 --create-home ffs
COPY backend ./backend
COPY web ./web
COPY scripts/migrate_sqlite_to_postgres.py scripts/create_admin.py ./scripts/
# The in-app Development area reads the release manifests, the decisions register, the roadmap and the README.
COPY README.md ./
COPY docs/evidence ./docs/evidence
COPY docs/ENGINEERING_DECISIONS_REGISTER.md docs/roadmap.json ./docs/
RUN mkdir /app/data && chown ffs:ffs /app/data
USER ffs
ENV FFS_DB_PATH=/app/data/workbench.sqlite \
    FFS_PDF_BROWSER=/usr/bin/chromium FFS_PDF_NO_SANDBOX=1 \
    FFS_MODE=production FFS_WORKERS=2 FFS_PORT=8787
EXPOSE 8787
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"FFS_PORT\"]}/api/ready', timeout=4)"
CMD ["sh", "-c", "exec python -m uvicorn backend.app:app --host 0.0.0.0 --port \"$FFS_PORT\" --workers \"$FFS_WORKERS\" --proxy-headers --forwarded-allow-ips '*' --no-server-header"]
