#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
virtual_python="$project_root/.venv/bin/python"
check_python='import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'

if ! command -v npm >/dev/null 2>&1; then
  printf '%s\n' 'Install Node.js 24 LTS before running setup.' >&2
  exit 1
fi

if [[ ! -x "$virtual_python" ]]; then
  interpreter="${PDF_TOOLKIT_PYTHON:-python3}"
  if ! "$interpreter" -c "$check_python"; then
    printf '%s\n' 'Install Python 3.11 or newer, or set PDF_TOOLKIT_PYTHON.' >&2
    exit 1
  fi
  "$interpreter" -m venv "$project_root/.venv"
fi

if ! "$virtual_python" -c "$check_python"; then
  printf '%s\n' 'The existing .venv requires Python 3.11 or newer.' >&2
  exit 1
fi
"$virtual_python" -m pip install --disable-pip-version-check -r "$project_root/backend/requirements.txt"

(
  cd -- "$project_root/frontend"
  npm ci --engine-strict --no-audit --no-fund
  npm run build
)

if [[ ! -e "$project_root/.env" && ! -L "$project_root/.env" ]]; then
  cp -- "$project_root/.env.example" "$project_root/.env"
fi

printf '%s\n' 'Setup complete. Run bash scripts/start.sh from the project folder.'
