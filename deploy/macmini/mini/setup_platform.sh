#!/bin/bash
# Runs ON THE MAC MINI. Installs what BIOME needs on the mini itself: SuperCollider,
# Python 3.12, and the power setting that keeps the mini awake while it plays.
# Safe to run again: anything already in place is left alone.
# Started from the MacBook with `deploy/macmini/macmini.sh setup` (asks for the mini's
# password for the two steps that need an administrator: Python and the power setting).
# Installs no Homebrew, no Xcode tools and no background services.
set -euo pipefail
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8  # the MacBook sends C.UTF-8, unknown on Monterey
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=../versions.env
. "$HERE/versions.env"
DL="$HOME/BIOME/downloads"
mkdir -p "$DL"

say() { printf '\n== %s\n' "$*"; }

fetch() {  # fetch URL FILE SHA256
  local url="$1" file="$DL/$2" sum="$3"
  if [[ ! -f "$file" ]] || [[ "$(shasum -a 256 "$file" | cut -d' ' -f1)" != "$sum" ]]; then
    echo "Downloading $2"
    curl -fL --retry 3 -o "$file.part" "$url"
    mv "$file.part" "$file"
  fi
  if [[ "$(shasum -a 256 "$file" | cut -d' ' -f1)" != "$sum" ]]; then
    echo "$2 does not match its expected checksum. Stopping; nothing was installed." >&2
    exit 1
  fi
  echo "$2: checksum OK"
}

say "This Mac"
echo "macOS $(sw_vers -productVersion) ($(uname -m)), $(scutil --get ComputerName)"

say "SuperCollider $SC_VERSION"
SC_APP=/Applications/SuperCollider.app
have_sc="$(defaults read "$SC_APP/Contents/Info" CFBundleShortVersionString 2>/dev/null || true)"
if [[ "$have_sc" == "$SC_VERSION" ]]; then
  echo "Already installed."
elif [[ -n "$have_sc" ]]; then
  echo "SuperCollider $have_sc is installed. Leaving it; move it out of Applications and"
  echo "run setup again to install $SC_VERSION."
else
  fetch "$SC_URL" "SuperCollider-$SC_VERSION.dmg" "$SC_SHA256"
  mnt="$(mktemp -d /tmp/biome-sc.XXXX)"
  hdiutil attach -nobrowse -readonly -mountpoint "$mnt" "$DL/SuperCollider-$SC_VERSION.dmg" >/dev/null
  ditto "$mnt/SuperCollider.app" "$SC_APP"   # /Applications is writable by admin users
  hdiutil detach "$mnt" >/dev/null
  echo "Installed."
fi
spctl -a "$SC_APP" && echo "Gatekeeper accepts it (notarised)."
"$SC_APP/Contents/Resources/scsynth" -v

say "Python $PY_VERSION"
if [[ -x "$PY_BIN" ]] && [[ "$("$PY_BIN" -c 'import platform; print(platform.python_version())')" == "$PY_VERSION" ]]; then
  echo "Already installed."
else
  fetch "$PY_URL" "python-$PY_VERSION.pkg" "$PY_SHA256"
  pkgutil --check-signature "$DL/python-$PY_VERSION.pkg" | grep -q "Notarization: trusted" \
    || { echo "The Python installer is not notarised by Apple. Stopping." >&2; exit 1; }
  echo "Installing (asks for the mini's password)."
  sudo installer -pkg "$DL/python-$PY_VERSION.pkg" -target / -applyChoiceChangesXML "$HERE/python-choices.xml"
fi
"$PY_BIN" --version

say "Power"
# Keep the computer and disk awake so a playing session is never cut off; the screen
# may still sleep. Before setup the mini had: sleep 1, disksleep 10, powernap 1.
if pmset -g | grep -Eq '^ sleep +0' && pmset -g | grep -Eq '^ disksleep +0'; then
  echo "Already set: the mini does not sleep."
else
  echo "Setting: no system or disk sleep, no Power Nap (asks for the password)."
  sudo pmset -a sleep 0 disksleep 0 powernap 0
fi
pmset -g | grep -E '^ (sleep|disksleep|displaysleep|powernap) '

say "Folders"
mkdir -p "$HOME/BIOME/releases" "$HOME/BIOME/venvs" "$HOME/BIOME/logs" "$HOME/BIOME/run" \
         "$HOME/Music/BIOME Samples"
echo "~/BIOME (releases, logs) and ~/Music/BIOME Samples are ready."

say "Setup finished"
