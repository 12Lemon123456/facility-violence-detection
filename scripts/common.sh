# -*- shellcheck shell=bash -*-
set -euo pipefail

APP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"

export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
export APP_ROOT PYTHON

cd "${APP_ROOT}"
