#!/usr/bin/env bash
# auto-clip.sh — fully automatic: detect match boundaries, then clip.
#
# Usage:
#   ./auto-clip.sh <youtube-url> [--out DIR] [--quality 720|1080|480] [--review]
#
# Steps:
#   1. auto-detect.py picks chapters (if present) or asks Claude to read the
#      transcript and identify matches.
#   2. Writes auto-clips.txt next to your shell.
#   3. If --review is passed, pauses for you to edit the file before clipping.
#   4. Runs clip-vod.sh against the generated file.

set -euo pipefail

URL=""
OUT_DIR="./clips"
QUALITY="720"
REVIEW=0
EXTRA_DETECT=()
EXTRA_CLIP=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out)        OUT_DIR="$2"; shift 2 ;;
    --quality)    QUALITY="$2"; shift 2 ;;
    --review)     REVIEW=1; shift ;;
    --no-llm)     EXTRA_DETECT+=("--no-llm"); shift ;;
    --force-llm)  EXTRA_DETECT+=("--force-llm"); shift ;;
    --whole)      EXTRA_CLIP+=("--whole"); shift ;;
    -h|--help)
      sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *)
      [[ -z "$URL" ]] && URL="$1" || { echo "unexpected arg: $1" >&2; exit 1; }
      shift ;;
  esac
done

[[ -z "$URL" ]] && { echo "missing YouTube URL" >&2; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLIPS_FILE="auto-clips.txt"

python3 "$SCRIPT_DIR/auto-detect.py" "$URL" -o "$CLIPS_FILE" "${EXTRA_DETECT[@]}"

if [[ $REVIEW -eq 1 ]]; then
  echo
  echo "Edit $CLIPS_FILE now if needed, then press Enter to continue (Ctrl-C to abort)."
  read -r _
fi

"$SCRIPT_DIR/clip-vod.sh" "$URL" "$CLIPS_FILE" --out "$OUT_DIR" --quality "$QUALITY" "${EXTRA_CLIP[@]}"
