#!/usr/bin/env bash
# Check conda Python, key deps, and Node.js for the Smart Prison system.
set -euo pipefail
source "$(dirname "$0")/common.sh"

echo "=== Smart Prison (macOS): environment check ==="
echo "APP_ROOT:  ${APP_ROOT}"
echo "ENV_ROOT:  ${ENV_ROOT}"
echo "PYTHON:    ${PYTHON}"

if [[ ! -x "${PYTHON}" ]]; then
  echo "ERROR: Python not found. Activate conda env Central_Judicial_Police_mac first."
  exit 1
fi

"${PYTHON}" -c "import sys, struct; print('Python', sys.version); print('Bits', struct.calcsize('P') * 8)"
"${PYTHON}" -c "import flask; print('flask OK')"
"${PYTHON}" -c "import waitress; print('waitress OK')" 2>/dev/null || echo "WARN: waitress missing — run install_env.sh"
"${PYTHON}" -c "import torch; print('torch OK')" 2>/dev/null || echo "WARN: torch missing — run install_env.sh"

if command -v npm >/dev/null 2>&1; then
  echo "npm $(npm -v)"
else
  echo "WARN: npm not found. Install Node.js LTS for the frontend."
fi

if [[ -f frontend/dist/index.html ]]; then
  echo "frontend/dist: OK"
else
  echo "WARN: frontend/dist missing — run install_env.sh or: cd frontend && npm run build"
fi

echo "OK"
