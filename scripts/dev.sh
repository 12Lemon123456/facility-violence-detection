#!/usr/bin/env bash
# Development start: backend + Vite dev server with HMR.
set -euo pipefail
source "$(dirname "$0")/common.sh"

echo "Allocating ports..."
"${PYTHON}" auto_port.py

echo "Starting in DEV mode (Ctrl+C to stop)..."
exec "${PYTHON}" launcher.py --dev "$@"
