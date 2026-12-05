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
if ! .venv/bin/python -m pip install --quiet --retries 3 --upgrade pip \
     || ! .venv/bin/python -m pip install --quiet --retries 3 -r requirements.txt; then
  echo "Installing dependencies failed. Check the internet connection and run ./setup_mac.sh again." >&2
  exit 1
fi

# The window needs PySide6, which needs macOS 14 or later. Without it, BIOME's sound,
# MIDI monitor and ./run_mac.sh play still work.
MACOS_MAJOR="$(sw_vers -productVersion | cut -d. -f1)"
if [[ "$MACOS_MAJOR" -ge 14 ]]; then
  echo "Installing the window library (PySide6, about 100 MB the first time)"
  if ! .venv/bin/python -m pip install --quiet --retries 3 -r requirements-gui.txt; then
    echo "The window library did not install. Sound, MIDI and './run_mac.sh play' still work." >&2
    echo "Check the internet connection and run ./setup_mac.sh again for the window." >&2
  fi
else
  echo "This Mac runs macOS $(sw_vers -productVersion). BIOME's window needs macOS 14 or later," >&2
  echo "so it is not installed. Sound, MIDI and './run_mac.sh play' still work." >&2
fi

# Your sample folder (the shared sample library). BIOME only reads from it.
mkdir -p "$HOME/Music/BIOME Samples"

echo
.venv/bin/python -m biome --check || true
echo
echo "Setup finished. Start BIOME with ./run_mac.sh"
