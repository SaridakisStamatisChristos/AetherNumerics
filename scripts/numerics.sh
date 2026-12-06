#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
exec "${AETHER_VENV:-$ROOT/.venv}/bin/python" -m aethernumerics.cli "$@"
