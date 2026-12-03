#!/bin/bash
# Runs ON THE MAC MINI, called by `macmini.sh deploy`. Prepares one release folder that
# the MacBook has just copied into ~/BIOME/releases: gives it a Python environment and
# checks it. It does not switch to the release; biomectl.sh does that.
#
# Environments live in ~/BIOME/venvs, one per set of requirements, so a release with the
# same dependencies as the last one reuses its environment (quick, and works offline).
# On the mini the window library comes from requirements-gui-monterey.txt (PySide6
# 6.9.3) instead of the release's requirements-gui.txt (6.12.1 needs macOS 14).
set -euo pipefail
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8  # the MacBook sends C.UTF-8, unknown on Monterey
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/versions.env"
REL="${1:?usage: install_release.sh RELEASE_FOLDER}"
cd "$REL"

[[ -x "$PY_BIN" ]] || { echo "Python $PY_VERSION is not installed. Run 'macmini.sh setup' first." >&2; exit 1; }
[[ -f requirements.txt ]] || { echo "$REL has no requirements.txt: not a BIOME release." >&2; exit 1; }

GUI_REQ="$HERE/requirements-gui-monterey.txt"
MAJOR="$(sw_vers -productVersion | cut -d. -f1)"
[[ "$MAJOR" -ge 14 ]] && GUI_REQ="$REL/requirements-gui.txt"

KEY="$( { cat requirements.txt "$GUI_REQ"; "$PY_BIN" -V; uname -m; } | shasum -a 256 | cut -c1-12)"
VENV="$HOME/BIOME/venvs/$KEY"
if [[ ! -x "$VENV/bin/python" ]]; then
  echo "New Python environment $KEY (dependencies changed, or the first deploy)"
  # The environment's scripts hold its path, so it is built under its final name and
  # removed again if anything fails (a half-built one is never reused).
  rm -rf "$VENV"
  "$PY_BIN" -m venv "$VENV"
  # pip is the one bundled with Python (not upgraded), so the result is reproducible.
  if ! "$VENV/bin/python" -m pip install --quiet --retries 3 --disable-pip-version-check \
         -r requirements.txt -r "$GUI_REQ"; then
    rm -rf "$VENV"
    echo "Installing dependencies failed (internet?). Nothing was switched." >&2
    exit 1
  fi
  { cat requirements.txt "$GUI_REQ"; } > "$VENV/biome-requirements.txt"
else
  echo "Reusing Python environment $KEY"
fi
ln -sfn "$VENV" .venv

echo "Installed packages:"
.venv/bin/python -m pip freeze | sed 's/^/  /'
echo
.venv/bin/python -m biome --version
.venv/bin/python -m biome --check || true
