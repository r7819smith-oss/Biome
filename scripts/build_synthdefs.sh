#!/usr/bin/env bash
# Developer tool: compile SynthDef sources with sclang. Not needed for normal use,
# because the compiled .scsyndef files are committed (ARCHITECTURE.md AD-1).
set -euo pipefail
cd "$(dirname "$0")/.."
SCLANG="${SCLANG:-}"
if [[ -z "$SCLANG" ]]; then
  for c in /Applications/SuperCollider.app/Contents/MacOS/sclang "$(command -v sclang || true)"; do
    if [[ -n "$c" && -x "$c" ]]; then SCLANG="$c"; break; fi
  done
fi
if [[ -z "$SCLANG" ]]; then echo "sclang not found. Set SCLANG=/path/to/sclang" >&2; exit 1; fi
QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}" "$SCLANG" sc/build_synthdefs.scd "$PWD/sc/synthdefs"
