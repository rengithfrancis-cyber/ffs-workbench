#!/usr/bin/env bash
# Start the FFS Workbench on a separate demo workspace (data/demo-workspace.sqlite).
# The normal workspace (data/workbench.sqlite) is not opened. DEMO_RESET=1 rebuilds the demo data.
set -euo pipefail
cd "$(dirname "$0")/.."
task_python="${FFS_PYTHON:-python3}"
if [[ -z "${FFS_PYTHON:-}" ]] && [[ -x .venv/bin/python ]] && .venv/bin/python -c 'import fastapi,uvicorn' 2>/dev/null; then
  task_python=.venv/bin/python
fi
demo_db="${FFS_DEMO_DB:-data/demo-workspace.sqlite}"
if [[ ! -f "$demo_db" || "${DEMO_RESET:-0}" == "1" ]]; then
  FFS_DB_PATH="$demo_db" "$task_python" scripts/seed_demo_workspace.py --database "$demo_db" --force
fi
export FFS_DB_PATH="$demo_db" FFS_WORKSPACE_NAME="Demo workspace" FFS_WORKSPACE_DEMO=1
echo "FFS Workbench demo: http://127.0.0.1:${FFS_PORT:-8788}"
exec "$task_python" -m uvicorn backend.app:app --host 127.0.0.1 --port "${FFS_PORT:-8788}"
