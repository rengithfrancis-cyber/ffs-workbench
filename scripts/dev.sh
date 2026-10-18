#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
task_python="${FFS_PYTHON:-python3}"
if [[ -z "${FFS_PYTHON:-}" ]] && [[ -x .venv/bin/python ]] && .venv/bin/python -c 'import fastapi,uvicorn' 2>/dev/null; then
  task_python=.venv/bin/python
fi
exec "$task_python" -m uvicorn backend.app:app --host 127.0.0.1 --port "${FFS_PORT:-8787}"
