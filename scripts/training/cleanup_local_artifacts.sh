#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "Cleaning regeneratable files under: $ROOT_DIR"

# Avoid touching Conda environment internals.
EXCLUDES=(
  -path "./bin" -o -path "./bin/*"
  -o -path "./conda-meta" -o -path "./conda-meta/*"
  -o -path "./include" -o -path "./include/*"
  -o -path "./lib" -o -path "./lib/*"
  -o -path "./man" -o -path "./man/*"
  -o -path "./share" -o -path "./share/*"
  -o -path "./ssl" -o -path "./ssl/*"
  -o -path "./etc" -o -path "./etc/*"
)

safe_find() {
  # shellcheck disable=SC2048,SC2086
  find . \( "${EXCLUDES[@]}" \) -prune -o "$@"
}

safe_find -name ".DS_Store" -type f -print -delete
safe_find -name "__pycache__" -type d -print -exec rm -rf {} +
safe_find -name "*.pyc" -type f -print -delete
safe_find -name ".ipynb_checkpoints" -type d -print -exec rm -rf {} +

mkdir -p artifacts/zips

shopt -s nullglob
ZIPS=( *.zip )
if (( ${#ZIPS[@]} > 0 )); then
  echo "Archiving zip files to artifacts/zips/"
  for z in "${ZIPS[@]}"; do
    # Keep filename; overwrite if re-run.
    mv -f -- "$z" "artifacts/zips/$z"
  done
else
  echo "No root-level *.zip files to archive."
fi
shopt -u nullglob

echo "Done."

