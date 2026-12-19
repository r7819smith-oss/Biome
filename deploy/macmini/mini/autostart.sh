#!/bin/bash
# Runs ON THE MAC MINI. Optional start of BIOME when the mini logs in (0.10.16a1, Roy chose
# "A: BIOME-only agent, off by default", 2026-12-19). Nothing here is on unless you run `on`.
#
#   autostart.sh on       install the login agent (it starts at the next login, and now)
#   autostart.sh off      stop the agent and remove its file (BIOME keeps playing if it is)
#   autostart.sh status   is it installed, loaded, paused; is a watch running
#   autostart.sh run      what the agent runs (not for typing)
#
# The agent only runs `biomectl.sh watch` (0.10.13a1) after some waiting; the watch starts BIOME
# through Terminal, as `biomectl.sh start` always has, so Terminal's microphone permission applies.
# Pause for one boot: create ~/BIOME/run/no-autostart (remove it to un-pause).
# Stays out of the way if Genvolve is running (it must never start two apps on one UMC22).
B="$HOME/BIOME"
HERE="$(cd "$(dirname "$0")" && pwd)"
LABEL="com.biome.autostart"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PAUSEF="$B/run/no-autostart"
LOG="$B/logs/autostart.log"
mkdir -p "$B/run" "$B/logs"
alog() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }
DOMAIN="gui/$(id -u)"

cmd_on() {
  [[ -L "$B/current" ]] || { echo "Nothing deployed yet. Run: macmini.sh deploy" >&2; exit 1; }
  mkdir -p "$HOME/Library/LaunchAgents"
  cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>$B/bin/autostart.sh</string><string>run</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
PL
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
  launchctl bootstrap "$DOMAIN" "$PLIST" || { echo "launchctl could not load the agent (is someone logged in on the mini's screen?)." >&2; exit 1; }
  alog "agent installed and loaded"
  echo "Auto-start is ON. BIOME will start by itself at each login (after waiting for the UMC22)."
  echo "Turn it off: macmini.sh autostart off      Pause one boot: touch ~/BIOME/run/no-autostart"
}

cmd_off() {
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  alog "agent removed"
  echo "Auto-start is OFF (agent removed). BIOME itself was not stopped."
}

cmd_status() {
  [[ -f "$PLIST" ]] && echo "agent file: installed ($PLIST)" || echo "agent file: not installed (auto-start is off)"
  launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1 && echo "agent: loaded" || echo "agent: not loaded"
  [[ -e "$PAUSEF" ]] && echo "paused: yes ($PAUSEF exists)" || echo "paused: no"
  if [[ -s "$B/run/watch.pid" ]] && ps -p "$(cat "$B/run/watch.pid")" >/dev/null 2>&1; then
    echo "watch: running (PID $(cat "$B/run/watch.pid"))"; else echo "watch: not running"; fi
  [[ -f "$LOG" ]] && { echo "last lines of $LOG:"; tail -n 6 "$LOG"; }
  return 0
}

cmd_run() {
  alog "agent run: start"
  if [[ -e "$PAUSEF" ]]; then alog "paused ($PAUSEF exists): doing nothing"; exit 0; fi
  # A best guess at Genvolve's process name (its repo is not visible to BIOME); a wrong guess only
  # means this check never fires.
  if pgrep -if "genvolve" >/dev/null 2>&1; then alog "Genvolve is running: not starting BIOME"; exit 0; fi
  local i
  for i in $(seq 1 60); do who | grep -q console && break; sleep 2; done    # desktop session, up to 2 min
  who | grep -q console || alog "no desktop session after 2 min; going on anyway"
  for i in $(seq 1 30); do                                                  # UMC22, up to 1 min
    system_profiler SPAudioDataType 2>/dev/null | grep -qi "USB Audio CODEC" && break; sleep 2
  done
  system_profiler SPAudioDataType 2>/dev/null | grep -qi "USB Audio CODEC" \
    && alog "UMC22 found" || alog "UMC22 not found after 1 min; starting BIOME anyway (restart BIOME once it is plugged in)"
  [[ -e "$PAUSEF" ]] && { alog "paused while waiting: doing nothing"; exit 0; }
  alog "starting the gig watch"
  exec "$HERE/biomectl.sh" watch
}

case "${1:-status}" in
  on) cmd_on ;; off) cmd_off ;; status) cmd_status ;; run) cmd_run ;;
  *) echo "autostart.sh: on | off | status" >&2; exit 2 ;;
esac
