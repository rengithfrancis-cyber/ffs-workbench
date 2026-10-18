#!/usr/bin/env bash
# Back up the PostgreSQL workspace to deploy/backups/ffs-<UTC time>.dump (pg_dump custom format). Schedule it (cron or a
# systemd timer) and copy the files off the host. Restore: see docs/DEPLOYMENT.md.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p backups
stamp=$(date -u +%Y%m%dT%H%M%SZ)
docker compose -f docker-compose.yml --env-file .env exec -T db pg_dump -U ffs -d ffs --format=custom >| "backups/ffs-$stamp.dump"
# Keep 30 days locally.
find backups -name 'ffs-*.dump' -mtime +30 -delete
echo "backups/ffs-$stamp.dump"
