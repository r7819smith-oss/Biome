#!/bin/bash
# Runs ON THE MACBOOK. Everything for the BIOME Mac mini in one command. See MAC_MINI.md.
#
#   deploy/macmini/macmini.sh setup              install SuperCollider, Python, power setting (once)
#   deploy/macmini/macmini.sh deploy [REF]       copy a commit to the mini and make it current
#                                                (default: the latest milestone build, DEPLOY_REF in
#                                                 deploy.env, fetched from GitHub; HEAD = this
#                                                 checkout; restarts BIOME if it was running)
#   deploy/macmini/macmini.sh start [ARGS]       start BIOME on the mini's screen (ARGS go to
#                                                run_mac.sh, e.g. --fullscreen)
#   deploy/macmini/macmini.sh stop | restart | status | list | logs [N] | perf [SECONDS] | diag | diagnostics
#   deploy/macmini/macmini.sh watch              gig watch: keeps BIOME running (starts it again if it ends); Ctrl-C ends the watch
#   deploy/macmini/macmini.sh autostart on|off|status   start BIOME at login (off unless turned on)
#   deploy/macmini/macmini.sh visuals [ARGS]     (optional, experiment) open the visualiser on the mini's screen;
#                                                visuals-stop ends it
#   deploy/macmini/macmini.sh rollback           back to the release before the last switch
#   deploy/macmini/macmini.sh use stable|NAME    switch to the stable or a named release
#   deploy/macmini/macmini.sh mark-stable        remember the current release as known good
#   deploy/macmini/macmini.sh test [--scsynth]   run BIOME's tests on the mini
#   deploy/macmini/macmini.sh heavy [MIN]        hands-off heavy visualiser run (Tide, then Light); heavy-report shows it
#   deploy/macmini/macmini.sh soak [MIN] [OPTS]  run scripts/soak_test.py on the mini
#   deploy/macmini/macmini.sh audio-device [NAME] list audio devices, or save the one BIOME uses
#   deploy/macmini/macmini.sh push-samples       copy the MacBook's BIOME Samples folder to the mini
#                                                (adds new files only; never deletes or overwrites)
#   deploy/macmini/macmini.sh ssh                open a shell on the mini
#
# Uses the SSH alias `biome-mini` (~/.ssh/config). Never stores passwords or keys.
set -euo pipefail
HOST="${BIOME_MINI_HOST:-biome-mini}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
SSH=(ssh -o LogLevel=ERROR "$HOST")

die() { echo "$*" >&2; exit 1; }

sync_tools() {  # the mini's own scripts live in ~/BIOME/bin, separate from releases
  "${SSH[@]}" 'mkdir -p ~/BIOME/bin'
  rsync -a --delete -e "ssh -o LogLevel=ERROR" \
    "$HERE/mini/" "$HERE/versions.env" "$HERE/python-choices.xml" \
    "$HERE/requirements-gui-monterey.txt" "$HOST:BIOME/bin/"
}

remote() { "${SSH[@]}" "~/BIOME/bin/biomectl.sh $(printf '%q ' "$@")"; }

cmd_deploy() {
  . "$HERE/deploy.env"
  local ref="${1:-$DEPLOY_REF}" sha short version name
  if [[ "$ref" == origin/* ]]; then
    echo "Fetching ${ref#origin/} from GitHub"
    git -C "$REPO" fetch -q origin "${ref#origin/}" || die "Could not fetch ${ref#origin/} (internet?)."
  fi
  sha="$(git -C "$REPO" rev-parse --verify "$ref^{commit}")" || die "Unknown commit or branch: $ref"
  short="${sha:0:7}"
  version="$(git -C "$REPO" show "$sha:biome/__init__.py" | sed -n 's/^__version__ = "\(.*\)"/\1/p')"
  [[ -n "$version" ]] || die "$ref does not look like BIOME (no biome/__init__.py version)."
  if [[ "$ref" == "HEAD" ]] && [[ -n "$(git -C "$REPO" status --porcelain --untracked-files=no)" ]]; then
    echo "Note: uncommitted changes are not deployed; only the last commit ($short) is."
  fi
  local running_sha
  running_sha="$("${SSH[@]}" 'sed -n "s/^commit *//p" ~/BIOME/current/DEPLOYED.txt 2>/dev/null' || true)"
  if [[ "$running_sha" == "$sha" ]] && [[ "${2:-}" != "--again" ]]; then
    echo "The mini already has this build: BIOME $version ($short, $(git -C "$REPO" log -1 --format=%s "$sha" | cut -c1-60))."
    echo "Nothing new to deploy. (To copy it again anyway: macmini.sh deploy $ref --again)"
    return
  fi
  name="$(date +%Y%m%d-%H%M%S)-v$version-$short"
  echo "Deploying BIOME $version ($short, $(git -C "$REPO" log -1 --format=%s "$sha" | cut -c1-60)) as $name"
  sync_tools
  "${SSH[@]}" "mkdir -p ~/BIOME/releases/$name.part"
  git -C "$REPO" archive --format=tar "$sha" | "${SSH[@]}" "tar -x -C ~/BIOME/releases/$name.part"
  "${SSH[@]}" "cat > ~/BIOME/releases/$name.part/DEPLOYED.txt" <<EOF
version  $version
commit   $sha
ref      $ref
subject  $(git -C "$REPO" log -1 --format=%s "$sha")
deployed $(date '+%Y-%m-%d %H:%M:%S') from $(scutil --get LocalHostName 2>/dev/null || hostname)
EOF
  "${SSH[@]}" "mv ~/BIOME/releases/$name.part ~/BIOME/releases/$name && ~/BIOME/bin/install_release.sh ~/BIOME/releases/$name"
  remote use "$name"
  echo "Tip: this script is part of the checkout you ran it from. If a newer command (such as diagnostics) says it is unknown, run: git -C \"$REPO\" checkout --detach $ref"
  echo "Deployed. The previous release stays on the mini: 'macmini.sh rollback' returns to it."
}

c="${1:-status}"; shift || true
case "$c" in
  setup)   sync_tools; ssh -t -o LogLevel=ERROR "$HOST" '~/BIOME/bin/setup_platform.sh' ;;
  deploy)  cmd_deploy "$@" ;;
  ssh)     exec ssh "$HOST" ;;
  push-samples)
           src="$HOME/Music/BIOME Samples/"
           [[ -d "$src" ]] || die "No folder $src on this MacBook."
           "${SSH[@]}" 'mkdir -p ~/"Music/BIOME Samples"'
           rsync -rtv --ignore-existing --exclude .DS_Store --exclude '._*' -e "ssh -o LogLevel=ERROR" \
             "$src" "$HOST:Music/BIOME\ Samples/"
           echo "Done. BIOME looks through the folder again when you open the Samples or System page." ;;
  watch)   sync_tools; exec ssh -t -o LogLevel=ERROR "$HOST" '~/BIOME/bin/biomectl.sh watch' ;;
  start|stop|restart|status|list|logs|perf|diag|diagnostics|heavy|heavy-report|use|rollback|mark-stable|test|soak|audio-device|visuals|visuals-stop|autostart)
           sync_tools; remote "$c" "$@" ;;
  -h|--help|help) sed -n "2,24p" "$0" | sed 's/^# \{0,1\}//' ;;
  *)       # not a command this (possibly older) script knows: let the mini's own, freshly synced
           # script try it, so a stale checkout still reaches newer commands (0.10.1a8)
           sync_tools; remote "$c" "$@" ;;
esac
