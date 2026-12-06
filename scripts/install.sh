#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
VENV="${AETHER_VENV:-$ROOT/.venv}"
"$PYTHON" -m venv "$VENV"
if [[ "${1:-}" == "--offline" ]]; then
  [[ $# == 3 ]] || { echo "Usage: install.sh --offline WHEELHOUSE LOCKFILE" >&2; exit 2; }
  "$VENV/bin/python" -m pip install --no-index --find-links "$2" --require-hashes -r "$3"
elif [[ $# == 0 ]]; then
  "$VENV/bin/python" -m pip install "$ROOT[studio]"
else
  echo "Usage: install.sh [--offline WHEELHOUSE LOCKFILE]" >&2; exit 2
fi
"$VENV/bin/aethernumerics" doctor --json
