#!/usr/bin/env bash
# Stop launcher and listeners on configured ports.
set -euo pipefail
source "$(dirname "$0")/common.sh"

exec "${PYTHON}" stop_services.py
