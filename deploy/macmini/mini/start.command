#!/bin/bash
# Runs ON THE MAC MINI, in a Terminal window on its own screen. `biomectl.sh start` opens
# this file with `open`, so BIOME runs in the desktop session, where macOS lets it use
# the audio devices and the screen (a program started straight from SSH cannot).
# Output goes to this window and to ~/BIOME/logs.
B="$HOME/BIOME"
mkdir -p "$B/logs" "$B/run"
# 0.10.20a1: only one start at a time. With the login agent on, the gig watch and a hand-typed
# `restart` could both open this file within a second; the second BIOME refused to run, but its
# start.command first took over latest.log and, on exit, deleted the PID file of the one that was
# playing (so `restart` said "did not start" and the log looked empty).
LOCK="$B/run/starting"
[[ -d "$LOCK" && -n "$(find "$LOCK" -maxdepth 0 -mmin +1 2>/dev/null)" ]] && rmdir "$LOCK" 2>/dev/null   # stale
if ! mkdir "$LOCK" 2>/dev/null; then echo "Another start is already in progress; this window does nothing."; exit 0; fi
( sleep 30; rmdir "$LOCK" 2>/dev/null ) &
LOCKER=$!
trap 'kill "$LOCKER" 2>/dev/null; rmdir "$LOCK" 2>/dev/null' EXIT
cd "$B/current" || { echo "No current BIOME release in $B/current."; exit 1; }
ARGS=()
if [[ -s "$B/run/start-args" ]]; then read -r -a ARGS < "$B/run/start-args"; fi
LOG="$B/logs/biome-$(date +%Y%m%d-%H%M%S).log"
ln -sfn "$LOG" "$B/logs/latest.log"
exec > >(tee -a "$LOG") 2>&1
echo "== BIOME starting $(date '+%Y-%m-%d %H:%M:%S')"
echo "release $(basename "$(pwd -P)")   arguments: ${ARGS[*]:-(none)}"
export PYTHONUNBUFFERED=1
./run_mac.sh ${ARGS[@]+"${ARGS[@]}"} &
PID=$!
echo "$PID" > "$B/run/biome.pid"
wait "$PID"
RC=$?
rm -f "$B/run/biome.pid"
echo "== BIOME stopped $(date '+%Y-%m-%d %H:%M:%S'), exit code $RC"
