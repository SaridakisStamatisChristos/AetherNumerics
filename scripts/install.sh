#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
VENV="${AETHER_VENV:-$ROOT/.venv}"
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else "Use Python 3.11 or 3.12")'
"$PYTHON" -m venv "$VENV"
if [[ "${1:-}" == "--offline" ]]; then
  [[ $# == 3 ]] || { echo "Usage: install.sh --offline WHEELHOUSE LOCKFILE" >&2; exit 2; }
  "$VENV/bin/python" -m pip install --no-index --only-binary=:all: --find-links "$2" --require-hashes -r "$3"
elif [[ $# == 0 ]]; then
  "$VENV/bin/python" -m pip install --only-binary=:all: "$ROOT[studio]"
else
  echo "Usage: install.sh [--offline WHEELHOUSE LOCKFILE]" >&2; exit 2
fi
"$VENV/bin/aethernumerics" doctor --json
