#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -d node_modules/@playwright/test ]]; then
  echo 'Browser test dependency is missing. Run npm install, then npx playwright install chromium.' >&2
  exit 2
fi
browser_python="${FFS_PYTHON:-python3}"
if [[ -z "${FFS_PYTHON:-}" ]] && [[ -x .venv/bin/python ]] && .venv/bin/python -c 'import fastapi,uvicorn' 2>/dev/null; then
  browser_python="$PWD/.venv/bin/python"
fi
"$browser_python" -c 'import fastapi, uvicorn, pydantic' || { echo 'Install requirements-dev.txt in your Python environment first.' >&2; exit 2; }
export FFS_PYTHON="$browser_python"
exec npm run test:browser -- "$@"
