#!/usr/bin/env bash
# Launch BIOME on macOS. Extra arguments are passed on (for example: ./run_mac.sh --check).
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x .venv/bin/python ]]; then
  echo "BIOME is not set up yet. Run ./setup_mac.sh first." >&2
  exit 1
fi
exec .venv/bin/python -m biome "$@"
