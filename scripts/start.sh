#!/usr/bin/env bash
# Production-style start: auto ports + Waitress backend + Vite preview.
set -euo pipefail
source "$(dirname "$0")/common.sh"

bash "${APP_ROOT}/scripts/check_env.sh" || true

echo "Allocating ports..."
"${PYTHON}" auto_port.py

echo "Starting services (Ctrl+C to stop)..."
exec "${PYTHON}" launcher.py "$@"
