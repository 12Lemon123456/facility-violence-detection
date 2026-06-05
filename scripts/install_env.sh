#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"

echo "=== Facility Violence Detection: install ==="

"${PYTHON}" -m pip install --upgrade pip wheel setuptools
"${PYTHON}" -m pip install -r requirements.txt

mkdir -p logs uploads/demo_alert cache config database frontend/public

if [[ ! -f config/runtime_port.json ]]; then
  cp config/runtime_port.json.example config/runtime_port.json 2>/dev/null || \
    "${PYTHON}" auto_port.py
fi

echo "Initializing SQLite..."
"${PYTHON}" -c "from backend.models_db import init_db; init_db()"

if [[ -f scripts/probe_mysql.py ]]; then
  "${PYTHON}" scripts/probe_mysql.py || true
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "WARN: npm not found. Install Node.js LTS, then:"
  echo "  cd ${APP_ROOT}/frontend && npm install && npm run build"
  exit 0
fi

pushd frontend >/dev/null
npm install
npm run build
popd >/dev/null

echo ""
echo "=== install finished ==="
echo "Next: ${APP_ROOT}/scripts/start.sh"
