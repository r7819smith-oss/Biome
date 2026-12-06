#!/bin/bash
# Runs ON THE MAC MINI, in a Terminal window on its own screen: a test that needs the
# audio devices (biomectl.sh test --scsynth, soak). It runs ~/BIOME/run/task.sh in the
# current release and writes its output to ~/BIOME/logs/task-latest.log and its exit
# code to ~/BIOME/run/task.rc, which biomectl.sh waits for.
B="$HOME/BIOME"
cd "$B/current" || exit 1
LOG="$B/logs/task-$(date +%Y%m%d-%H%M%S).log"
ln -sfn "$LOG" "$B/logs/task-latest.log"
rm -f "$B/run/task.rc"
export PYTHONUNBUFFERED=1
bash "$B/run/task.sh" > >(tee -a "$LOG") 2>&1
echo $? > "$B/run/task.rc"
