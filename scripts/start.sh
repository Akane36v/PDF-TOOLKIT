#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
virtual_python="$project_root/.venv/bin/python"

if [[ ! -x "$virtual_python" ]]; then
  printf '%s\n' 'Run bash scripts/setup.sh from the project folder first.' >&2
  exit 1
fi

cd -- "$project_root/backend"
exec "$virtual_python" -m app "$@"
