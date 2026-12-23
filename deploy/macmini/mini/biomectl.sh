#!/bin/bash
# Runs ON THE MAC MINI (from the MacBook: `macmini.sh <command>`, which calls this over
# SSH). Starts, stops and inspects BIOME, and chooses which release is current.
#
#   ~/BIOME/releases/<date>-v<version>-<commit>/   one folder per deploy, never changed
#   ~/BIOME/current   -> the release that `start` runs
#   ~/BIOME/previous  -> the release before the last switch (for `rollback`)
#   ~/BIOME/stable    -> the release you marked as known good
#   ~/BIOME/logs      BIOME's output, one file per start; latest.log is the newest
#
# Your samples (~/Music/BIOME Samples), presets and settings
# (~/Library/Application Support/BIOME) are outside these folders: deploys, switches and
# rollbacks never touch them.
set -euo pipefail
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8  # the MacBook sends C.UTF-8, unknown on Monterey
B="$HOME/BIOME"
HERE="$(cd "$(dirname "$0")" && pwd)"
PIDF="$B/run/biome.pid"
mkdir -p "$B/releases" "$B/logs" "$B/run"
STOPF="$B/run/stop-requested"   # written by stop; tells `watch` that BIOME was stopped on purpose
WATCHF="$B/run/watch.pid"

die() { echo "$*" >&2; exit 1; }
rel_name() { [[ -L "$B/$1" ]] && basename "$(readlink "$B/$1")" || echo "(none)"; }

biome_pid() {  # prints the PID if BIOME is running
  [[ -s "$PIDF" ]] || return 1
  local pid; pid="$(cat "$PIDF")"
  ps -p "$pid" -o command= 2>/dev/null | grep -q "biome" || { rm -f "$PIDF"; return 1; }
  echo "$pid"
}
# BIOME runs as python -m biome; scsynth is its child. Find both by command line too, in
# case BIOME was started by hand in Terminal rather than with `start`.
# Only BIOME's own: its Python, and the scsynth on BIOME's port (57510, or
# BIOME_SCSYNTH_PORT), never another app's audio server (coexistence review, AD-51).
SC_PORT="${BIOME_SCSYNTH_PORT:-57510}"
python_pids() { pgrep -i -f -- "python.* -m biome( |$)" || true; }   # -i: macOS shows the capital-P Python.app
scsynth_pids() { pgrep -f -- "scsynth .*-u ${SC_PORT}( |$)" || true; }

resolve_release() {  # NAME|stable|previous -> folder
  local want="$1"
  case "$want" in
    stable|previous|current) [[ -L "$B/$want" ]] || die "No $want release."; readlink "$B/$want" ;;
    *) local m; m="$(ls -d "$B/releases/"*"$want"* 2>/dev/null | head -2)"
       [[ -n "$m" ]] || die "No release matches '$want'. See: macmini.sh list"
       [[ "$(echo "$m" | wc -l)" -eq 1 ]] || die "'$want' matches more than one release."
       echo "$m" ;;
  esac
}

switch_to() {  # make FOLDER current; remember the old one as previous
  local target="$1" old=""
  [[ -x "$target/.venv/bin/python" ]] || die "$(basename "$target") is not installed (no Python environment)."
  [[ -L "$B/current" ]] && old="$(readlink "$B/current")"
  if [[ "$old" == "$target" ]]; then echo "Already current: $(basename "$target")"; return; fi
  [[ -n "$old" ]] && ln -sfn "$old" "$B/previous"
  ln -sfn "$target" "$B/current"
  echo "Current release: $(basename "$target")"
}

cmd_start() {
  if pid="$(biome_pid)"; then echo "BIOME is already running (PID $pid)."; return; fi
  [[ -z "$(python_pids)" ]] || die "BIOME is running outside biomectl (PID $(python_pids | tr '\n' ' ')). Quit it on the mini first."
  [[ -L "$B/current" ]] || die "Nothing deployed yet. Run: macmini.sh deploy"
  who | grep -q console || die "Nobody is logged in on the mini's screen, so BIOME cannot use audio or show its window. Log in (Screen Sharing) and try again."
  printf '%s\n' "$*" > "$B/run/start-args"
  # 0.10.15a1: an audio server left behind by a BIOME that is gone holds BIOME's port and
  # would stop the new one from sounding. It is BIOME's own (its port only), so end it first.
  if [[ -n "$(scsynth_pids)" ]]; then
    echo "An audio server was left behind (PID $(scsynth_pids | tr '\n' ' ')): ending it."
    kill -TERM $(scsynth_pids) 2>/dev/null || true
    for _ in 1 2 3 4; do [[ -z "$(scsynth_pids)" ]] && break; sleep 1; done
    [[ -z "$(scsynth_pids)" ]] || kill -KILL $(scsynth_pids) 2>/dev/null || true
    sleep 1
  fi
  rm -f "$STOPF"
  open "$HERE/start.command"
  for _ in $(seq 1 20); do
    sleep 1
    if pid="$(biome_pid)"; then echo "BIOME started (PID $pid), release $(rel_name current)."; echo "Log: macmini.sh logs"; return; fi
  done
  echo "---- last lines of the log:"; tail -n 15 "$B/logs/latest.log" 2>/dev/null || true
  die "BIOME did not start within 20 seconds. See: macmini.sh logs"
}

cmd_stop() {
  local pid
  if ! pid="$(biome_pid)"; then
    [[ -z "$(python_pids)" ]] || { echo "BIOME was started by hand (PID $(python_pids | tr '\n' ' ')); asking it to quit."; pid="$(python_pids | head -1)"; }
  fi
  touch "$STOPF"
  [[ -n "${pid:-}" ]] || { echo "BIOME is not running."; return; }
  # SIGTERM: BIOME releases the voices, fades out, stops scsynth and resets the controllers.
  kill -TERM "$pid"
  for _ in $(seq 1 15); do
    sleep 1
    ps -p "$pid" >/dev/null 2>&1 || { rm -f "$PIDF"; echo "BIOME stopped."; break; }
  done
  if ps -p "$pid" >/dev/null 2>&1; then
    # 0.10.14a1: a BIOME that will not quit is ended (it used to stop here and block the deploy)
    echo "BIOME did not quit within 15 s (PID $pid): ending it."
    cmd_force_stop
    return
  fi
  [[ -z "$(scsynth_pids)" ]] || echo "Note: an audio server is still running (PID $(scsynth_pids | tr '\n' ' '))."
}

cmd_force_stop() {
  # 0.10.14a1: also the PID file's process and its children, and wait until they are gone
  # (before, a BIOME that was busy quitting could be missed and then blocked the next start).
  local p c i
  touch "$STOPF"
  local pids="$(python_pids) $(scsynth_pids)"
  if [[ -s "$PIDF" ]]; then p="$(cat "$PIDF")"; pids="$pids $p $(pgrep -P "$p" || true)"; fi
  for p in $(echo "$pids" | tr ' ' '\n' | sort -un); do
    for c in $(pgrep -P "$p" || true); do pids="$pids $c"; done
  done
  for p in $(echo "$pids" | tr ' ' '\n' | sort -un); do
    ps -p "$p" >/dev/null 2>&1 || continue
    ps -p "$p" -o command= 2>/dev/null | grep -q "biome.visualiser" && continue    # 0.10.74a1: the visualiser waits for BIOME
    echo "Ending PID $p"; kill -KILL "$p" 2>/dev/null || true
  done
  for i in 1 2 3 4 5; do [[ -z "$(python_pids)$(scsynth_pids)" ]] && break; sleep 1; done
  rm -f "$PIDF"
}

cmd_status() {
  echo "Mac mini: macOS $(sw_vers -productVersion), up $(uptime | sed 's/.*up \([^,]*\),.*/\1/')"
  echo "current:  $(rel_name current)"
  echo "stable:   $(rel_name stable)"
  echo "previous: $(rel_name previous)"
  if pid="$(biome_pid)"; then echo "BIOME:    running, PID $pid"
  elif [[ -n "$(python_pids)" ]]; then echo "BIOME:    running (started by hand), PID $(python_pids | tr '\n' ' ')"
  else echo "BIOME:    not running"; fi
  local p
  for p in $(python_pids) $(scsynth_pids); do
    ps -p "$p" -o pid=,%cpu=,rss=,etime=,comm= | awk '{printf "          PID %s  CPU %s%%  memory %.0f MB  running %s  %s\n", $1, $2, $3/1024, $4, $5}'
  done
  echo "Free disk: $(df -h / | awk 'NR==2 {print $4}')"
}

cmd_list() {
  local d mark
  for d in "$B/releases"/*/; do
    [[ -d "$d" ]] || continue
    d="${d%/}"; mark=""
    [[ "$(readlink "$B/current" 2>/dev/null)" == "$d" ]] && mark="$mark current"
    [[ "$(readlink "$B/stable" 2>/dev/null)" == "$d" ]] && mark="$mark stable"
    [[ "$(readlink "$B/previous" 2>/dev/null)" == "$d" ]] && mark="$mark previous"
    printf '%-48s %s\n' "$(basename "$d")" "$mark"
  done
}

cmd_logs() {
  local n="${1:-80}"
  [[ -e "$B/logs/latest.log" ]] || { echo "No BIOME log yet."; return; }
  echo "== $(readlink "$B/logs/latest.log")"
  tail -n "$n" "$B/logs/latest.log"
}

cmd_diagnostics() {  # 0.10.1a6: BIOME's own record of its internal errors and DSP peaks
  local f="$B/logs/diagnostics.txt"
  [[ -e "$f" ]] || f="$HOME/Library/Application Support/BIOME/diagnostics.txt"
  if [[ -e "$f" ]]; then echo "== $f"; cat "$f"
  else echo "No diagnostics report yet (BIOME writes one when it sees an internal error or a DSP peak over 100%)."
       echo "The BIOME log may still say more: macmini.sh logs 300"; fi
}

cmd_perf() {  # sample CPU and memory every 5 s for N seconds
  local secs="${1:-60}" end p
  end=$(( $(date +%s) + secs ))
  echo "time      process   CPU%   memory MB"
  while [[ $(date +%s) -lt $end ]]; do
    for p in $(python_pids) $(scsynth_pids); do
      ps -p "$p" -o %cpu=,rss=,comm= | awk -v t="$(date +%H:%M:%S)" '{n=$3; sub(".*/","",n); printf "%s  %-8s %5s   %6.0f\n", t, n, $1, $2/1024}'
    done
    [[ -n "$(python_pids)$(scsynth_pids)" ]] || echo "$(date +%H:%M:%S)  BIOME is not running"
    sleep 5
  done
  echo "Whole computer: $(top -l 1 -n 0 | grep -E '^CPU usage|^PhysMem' | tr '\n' ' ')"
}

cmd_diag() {
  echo "== Mac mini";  sw_vers | tr '\n' ' '; echo; sysctl -n machdep.cpu.brand_string; echo "$(( $(sysctl -n hw.memsize) / 1073741824 )) GB memory"
  echo "== Load";      uptime; top -l 1 -n 0 | grep -E '^CPU usage|^PhysMem'
  echo "== Disk";      df -h / | tail -1
  echo "== Power";     pmset -g | grep -E '^ (sleep|disksleep|displaysleep|powernap) '
  echo "== Logged in on screen"; who | grep console || echo "nobody (BIOME cannot start)"
  echo "== BIOME";     cmd_status
  echo "== Audio devices"
  system_profiler SPAudioDataType | grep -E '^        [^ ].*:$|Input Channels|Output Channels|Current SampleRate|Default (Input|Output) Device: Yes' | sed 's/^ *//'
  echo "== USB devices (controllers, audio interfaces)"
  system_profiler SPUSBDataType 2>/dev/null | grep -E '^ {8,}[A-Za-z].*:$' | sed 's/^ *//; s/:$//' | grep -vE 'Hub|IR Receiver|Bluetooth|USB 3.0 Bus|^BRCM' || echo "none"
  echo "== Software"
  defaults read /Applications/SuperCollider.app/Contents/Info CFBundleShortVersionString 2>/dev/null | sed 's/^/SuperCollider /' || echo "SuperCollider not installed"
  /Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 -V 2>/dev/null || echo "Python 3.12 not installed"
  if [[ -x "$B/current/.venv/bin/python" ]]; then
    echo "== BIOME check (current release)"
    (cd "$B/current" && .venv/bin/python -m biome --check) || true
  fi
  echo "== Recent crash reports"
  ls -t ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -iE 'python|scsynth' | head -5 || true
  echo "== Last lines of the BIOME log"; cmd_logs 30
}

run_task() {  # run a script in the desktop session and wait for it
  local script="$1" timeout="$2"
  who | grep -q console || die "Nobody is logged in on the mini's screen."
  printf '%s\n' "$script" > "$B/run/task.sh"
  rm -f "$B/run/task.rc"
  open "$HERE/task.command"
  local waited=0
  while [[ ! -s "$B/run/task.rc" ]]; do
    sleep 5; waited=$((waited + 5))
    [[ $waited -lt $timeout ]] || die "Still running after ${timeout} s. See ~/BIOME/logs/task-latest.log on the mini."
  done
  sleep 1
  echo "(last 40 lines; whole output in $(readlink "$B/logs/task-latest.log"))"; tail -n 40 "$B/logs/task-latest.log"
  return "$(cat "$B/run/task.rc")"
}

cmd_test() {
  [[ -L "$B/current" ]] || die "Nothing deployed yet."
  if [[ "${1:-}" == "--scsynth" ]]; then
    biome_pid >/dev/null && die "Stop BIOME first (tests use the audio server)."
    echo "Running the tests with the real audio server, on the mini's desktop. Makes quiet sound."
    run_task 'BIOME_SCSYNTH_TESTS=1 .venv/bin/python -m unittest discover -s tests' 1800
  else
    cd "$B/current" && QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests 2>&1 | tail -25
  fi
}

cmd_watch() {  # 0.10.13a1 gig watch: starts BIOME if needed and starts it again if it ends by itself
  # Run it in a Terminal window (the mini's own, or `macmini.sh watch`). Ctrl-C ends the watch and
  # leaves BIOME playing. `stop` ends BIOME and the watch together. No auto-start at login.
  local interval="${BIOME_WATCH_SECONDS:-3}" log="$B/logs/watch.log" i
  local -a times=()
  if [[ -s "$WATCHF" ]] && ps -p "$(cat "$WATCHF")" >/dev/null 2>&1; then
    die "A watch is already running (PID $(cat "$WATCHF")). Ctrl-C it first."
  fi
  echo $$ > "$WATCHF"
  trap 'rm -f "$WATCHF"; echo "Watch ended."; exit 0' INT TERM
  trap 'rm -f "$WATCHF"' EXIT
  wlog() { local m; m="$(date '+%Y-%m-%d %H:%M:%S') $*"; echo "$m"; echo "$m" >> "$log"; }
  rm -f "$STOPF"
  wlog "Watch started. BIOME is started again if it ends. Ctrl-C ends the watch (BIOME keeps playing)."
  while true; do
    if [[ -e "$STOPF" ]]; then
      for i in $(seq 1 20); do [[ -e "$STOPF" ]] || break; sleep 1; done   # a restart clears it again
      if [[ -e "$STOPF" ]]; then wlog "BIOME was stopped on purpose; the watch ends."; return 0; fi
    fi
    if ! biome_pid >/dev/null && [[ -z "$(python_pids)" ]] && [[ ! -d "$B/run/starting" ]]; then   # 0.10.20a1: not while a start is in progress
      # BIOME has gone. If its audio server is left behind, give its own watchdog 5 s, then end it.
      for i in 1 2 3 4 5; do [[ -z "$(scsynth_pids)" ]] && break; sleep 1; done
      for i in $(scsynth_pids); do kill -KILL "$i" 2>/dev/null || true; done
      [[ -e "$STOPF" ]] && continue
      local now keep=() t; now=$(date +%s)
      for t in ${times[@]+"${times[@]}"}; do (( now - t < 120 )) && keep+=("$t"); done
      times=(${keep[@]+"${keep[@]}"} "$now")
      if (( ${#times[@]} > 4 )); then
        wlog "BIOME has ended ${#times[@]} times in 2 minutes. Waiting 30 s before the next try."
        sleep 30; [[ -e "$STOPF" ]] && continue
      fi
      wlog "BIOME is not running: starting it."
      if (cmd_start) >> "$log" 2>&1; then wlog "BIOME started."; else wlog "Start failed (see above). Trying again."; fi
    fi
    sleep "$interval"
  done
}

cmd_soak() {  # soak MINUTES [extra soak_test.py options]
  local mins="${1:-60}"; shift || true
  biome_pid >/dev/null && die "Stop BIOME first (the soak test runs its own audio server)."
  echo "Soak test for $mins minutes on the mini's desktop (quiet sound, -30 dB)."
  run_task ".venv/bin/python scripts/soak_test.py --minutes $mins $*" $(( mins * 60 + 600 ))
}

cmd_heavy() {   # 0.10.67a1: a hands-off heavy run of the visualiser: heavy [MINUTES per look] [--looks tide,light]
  [[ -L "$B/current" ]] || die "Nothing deployed yet. Run: macmini.sh deploy"
  biome_pid >/dev/null || [[ -n "$(python_pids)" ]] || die "BIOME is not running. Start it first: macmini.sh start"
  local pf="$B/run/heavy.pid"
  if [[ -s "$pf" ]] && ps -p "$(cat "$pf")" -o command= 2>/dev/null | grep -q heavy_run; then
    die "A heavy run is already going (PID $(cat "$pf")). Its progress: macmini.sh heavy-report"; fi
  local mins="${1:-15}"; shift || true
  : > "$B/logs/heavy-run.txt"
  cd "$B/current"
  local keep=""; command -v caffeinate >/dev/null && keep="caffeinate -i"
  nohup $keep .venv/bin/python scripts/heavy_run.py --minutes "$mins" "$@" >> "$B/logs/heavy-run.log" 2>&1 &
  echo $! > "$pf"
  echo "Heavy run started (PID $!): $mins minutes per look. You can close the Terminal and leave it."
  echo "It takes about $(( 2 * mins + 3 )) minutes for Tide and Light. Results: macmini.sh heavy-report"
}

cmd_heavy_report() {
  local f="$B/logs/heavy-run.txt" pf="$B/run/heavy.pid"
  if [[ -s "$pf" ]] && ps -p "$(cat "$pf")" -o command= 2>/dev/null | grep -q heavy_run; then
    echo "(the heavy run is still going)"; fi
  [[ -s "$f" ]] && cat "$f" || echo "No heavy run results yet."
  [[ -s "$B/logs/heavy-run.log" ]] && grep -i "error\|traceback\|could not" "$B/logs/heavy-run.log" | tail -5 || true
}

cmd_visuals() {   # 0.10.41a1: the optional visualiser, opened on the mini's screen like BIOME itself
  [[ -L "$B/current" ]] || die "Nothing deployed yet. Run: macmini.sh deploy"
  who | grep -q console || die "Nobody is logged in on the mini's screen. Log in (Screen Sharing) and try again."
  biome_pid >/dev/null || [[ -n "$(python_pids)" ]] || die "BIOME is not running. Start it first: macmini.sh start"
  printf '%s\n' "$*" > "$B/run/visuals-args"
  open "$HERE/visuals.command"
  echo "Visualiser opened on the mini's screen. To stop it: macmini.sh visuals-stop"
}

cmd_visuals_stop() {
  [[ -L "$B/current" ]] || die "Nothing deployed yet."
  (cd "$B/current" && .venv/bin/python -m biome.visualiser --stop)
}

usage() {
  cat <<'EOF'
biomectl.sh: start | stop [--force] | restart | status | list | logs [lines] | perf [seconds]
             diag | diagnostics | use <release|stable|previous> | rollback | mark-stable
             test [--scsynth] | soak [minutes] [soak options] | audio-device [NAME] | watch
             visuals [options] | visuals-stop   (optional visualiser, 0.10.41a1)
             heavy [minutes] [--looks tide,light] | heavy-report   (hands-off visualiser heavy run, 0.10.67a1)
             autostart on|off|status   (login agent, off unless you turn it on; 0.10.16a1)
EOF
}

c="${1:-status}"; shift || true
case "$c" in
  start)       cmd_start "$@" ;;
  stop)        if [[ "${1:-}" == "--force" ]]; then cmd_force_stop; else cmd_stop; fi ;;
  restart)     cmd_stop; cmd_start "$@" ;;
  status)      cmd_status ;;
  list)        cmd_list ;;
  logs)        cmd_logs "$@" ;;
  perf)        cmd_perf "$@" ;;
  heavy)       cmd_heavy "$@" ;;
  heavy-report) cmd_heavy_report ;;
  visuals)     cmd_visuals "$@" ;;
  visuals-stop) cmd_visuals_stop ;;
  diag)        cmd_diag ;;
  diagnostics) cmd_diagnostics ;;
  test)        cmd_test "$@" ;;
  soak)        cmd_soak "$@" ;;
  watch)       cmd_watch ;;
  autostart)   exec "$HERE/autostart.sh" "$@" ;;
  use|activate)
               t="$(resolve_release "${1:?which release?}")"
               running=0; biome_pid >/dev/null && running=1
               [[ $running -eq 1 ]] && cmd_stop
               switch_to "$t"
               [[ $running -eq 1 ]] && cmd_start
               true ;;
  rollback)    t="$(resolve_release previous)"
               running=0; biome_pid >/dev/null && running=1
               [[ $running -eq 1 ]] && cmd_stop
               switch_to "$t"
               [[ $running -eq 1 ]] && cmd_start
               true ;;
  audio-device)
               # Saves this computer's audio device in its own settings.json (not in the
               # code). Without a name: list the devices macOS sees.
               if [[ -z "${1:-}" ]]; then
                 system_profiler SPAudioDataType | grep -E '^        [^ ].*:$|Input Channels|Output Channels' | sed 's/^ *//'
               else
                 cd "$B/current" && .venv/bin/python -m biome --save-device "$1"
               fi ;;
  mark-stable) [[ -L "$B/current" ]] || die "Nothing deployed yet."
               ln -sfn "$(readlink "$B/current")" "$B/stable"; echo "Stable release: $(rel_name stable)" ;;
  *)           usage; exit 1 ;;
esac
