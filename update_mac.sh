#!/usr/bin/env bash
# Update BIOME from GitHub, then refresh dependencies.
# Refuses to run if you have local changes, so nothing is silently discarded.
set -euo pipefail
cd "$(dirname "$0")"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "This folder is not a git checkout of BIOME. Stopping." >&2
  exit 1
fi

if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "You have local changes to BIOME files:" >&2
  git status --short --untracked-files=no >&2
  echo "Nothing was updated. Commit or stash these changes first (or ask for help)." >&2
  exit 1
fi

echo "Updating branch $(git rev-parse --abbrev-ref HEAD)"
if ! git pull --ff-only; then
  echo "The update could not be downloaded (no internet, or the branch changed in an" >&2
  echo "unexpected way). Nothing was changed. Try again later, or ask for help." >&2
  exit 1
fi
./setup_mac.sh
