#!/bin/bash
# Runs ON THE MAC MINI, in a Terminal window on its own screen (opened by `biomectl.sh visuals`).
# The optional BIOME visualiser (0.10.41a1): a separate program that only reads BIOME's phone page.
# Close the window, press Esc or Q in the picture, or run `macmini.sh visuals-stop` to end it.
B="$HOME/BIOME"
mkdir -p "$B/logs" "$B/run"
cd "$B/current" || { echo "No current BIOME release in $B/current."; exit 1; }
ARGS=()
if [[ -s "$B/run/visuals-args" ]]; then read -r -a ARGS < "$B/run/visuals-args"; fi
echo "== BIOME visualiser starting $(date '+%Y-%m-%d %H:%M:%S')   arguments: ${ARGS[*]:-(none)}"
export PYTHONUNBUFFERED=1
.venv/bin/python -m biome.visualiser ${ARGS[@]+"${ARGS[@]}"} 2>&1 | tee -a "$B/logs/visuals.log"
echo "== BIOME visualiser stopped $(date '+%Y-%m-%d %H:%M:%S')"
