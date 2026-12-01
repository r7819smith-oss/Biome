#!/usr/bin/env bash
# BIOME setup for macOS. Safe to run repeatedly.
# Creates an isolated Python environment in .venv and installs pinned dependencies.
# Installs nothing system-wide and never uses sudo.
set -euo pipefail
cd "$(dirname "$0")"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "setup_mac.sh is for macOS. Stopping." >&2
  exit 1
fi

PYTHON="${BIOME_PYTHON:-python3.12}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Python 3.12 was not found." >&2
  echo "Install it from https://www.python.org/downloads/ (choose a 3.12.x macOS installer)," >&2
  echo "then run this script again." >&2
  exit 1
fi

if [[ -d .venv ]] && ! .venv/bin/python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' 2>/dev/null; then
  echo "The existing .venv is not Python 3.12. Move or delete the .venv folder, then run this again." >&2
  exit 1
fi

if [[ ! -d .venv ]]; then
  echo "Creating Python environment in .venv"
  "$PYTHON" -m venv .venv
fi

echo "Installing dependencies"
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt

echo
.venv/bin/python -m biome --check || true
echo
echo "Setup finished. Start BIOME with ./run_mac.sh"
