#!/usr/bin/env bash
# Build a zip of BIOME to send to a friend for testing.
# Usage: scripts/make_friend_zip.sh [output-folder]      (default: ./dist-zip)
# Takes only files committed in git (HEAD), so settings, access codes, logs, recordings,
# your own samples, .venv and the git history can never be included. Then removes the
# Mac mini deploy scripts, developer notes and the manual's build files, and adds
# docs/friend/START-HERE.md at the top.
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-dist-zip}"
VERSION="$(python3 -c "import re;print(re.search(r'\"(.+?)\"',open('biome/__init__.py').read().split('__version__')[1]).group(1))")"
NAME="BIOME-${VERSION}-for-testing"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/$NAME" "$OUT"
REPO="$PWD"
OUT="$(cd "$OUT" && pwd)"
git archive HEAD | tar -x -C "$STAGE/$NAME"
cd "$STAGE/$NAME"
rm -rf deploy MAC_MINI.md CLAUDE.md .gitignore tests \
       docs/manual/build.py docs/manual/diagrams.py docs/manual/manual.css docs/manual/manual.html \
       docs/manual/manual.src.html docs/manual/render_pdf.js docs/manual/screenshots.py docs/manual/images
cp "$REPO/docs/friend/START-HERE.md" START-HERE.md
cd "$STAGE"
rm -f "$OUT/$NAME.zip"
zip -qr -X "$OUT/$NAME.zip" "$NAME"
echo "Built $OUT/$NAME.zip"
