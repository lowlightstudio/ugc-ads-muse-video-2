#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 LOWLIGHT STUDIO
# UGC ads with Muse Video 2: installs the skill for Claude Code. Usage: bash install.sh
# It copies this folder to ~/.claude/skills/ugc-ads-muse-video-2 and checks Python and ffmpeg. Nothing is sent anywhere.
set -euo pipefail

SLUG="ugc-ads-muse-video-2"
case "${1:-}" in
  -h|--help) echo "usage: bash install.sh"; echo "  Installs the $SLUG skill into \${CLAUDE_SKILLS_DIR:-~/.claude/skills}."; exit 0 ;;
  "") ;;
  *) echo "unknown option: $1 (bash install.sh --help)"; exit 2 ;;
esac
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILLS="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
DEST="$SKILLS/$SLUG"

say() { printf "\n%s\n" "$*"; }

say "1. Python"
if ! command -v python3 >/dev/null 2>&1; then
  echo "   python3 is missing. Install it from python.org and run this again."; exit 1
fi
python3 - <<'PY'
import sys
if sys.version_info < (3, 9):
    sys.exit("   python3 3.9 or newer is needed (you have %d.%d)." % sys.version_info[:2])
print("   python3 %d.%d ok" % sys.version_info[:2])
PY

say "2. The skill, into $DEST"
mkdir -p "$SKILLS"
DEST_REAL="$(cd "$SKILLS" && pwd -P)/$SLUG"
if [ "$HERE" != "$DEST_REAL" ]; then
  rm -rf "$DEST.new"
  cp -R "$HERE" "$DEST.new"
  find "$DEST.new" \( -name "__pycache__" -o -name ".DS_Store" \) -prune -exec rm -rf {} + 2>/dev/null || true
  if [ -e "$DEST" ]; then echo "   updating the copy that was already there"; rm -rf "$DEST"; fi
  mv "$DEST.new" "$DEST"
fi
echo "   installed"

say "3. Optional tools"
if command -v ffmpeg >/dev/null 2>&1; then echo "   ffmpeg ok"; else echo "   ffmpeg not found: only needed to check a finished clip (macOS: brew install ffmpeg)"; fi
if [ -n "${APIMART_API_KEY:-}" ]; then echo "   APIMART_API_KEY is set"; else echo "   APIMART_API_KEY is not set: only needed to generate (export APIMART_API_KEY=...)"; fi

say "4. Self test (offline, nothing spent)"
python3 "$DEST/scripts/selftest.py" | tail -1

say "Done. In Claude Code, ask: \"make a UGC ad with Muse Video 2\""
echo "   Or try it now:  python3 \"$DEST/scripts/ugc.py\" example"
