#!/usr/bin/env bash
# clip-vod.sh — download specific matchups from a YouTube VOD as phone-friendly MP4s.
#
# Usage:
#   ./clip-vod.sh <youtube-url> <clips-file> [--out DIR] [--quality 720|1080|480] [--whole]
#
# clips-file format (one clip per line, # for comments):
#   HH:MM:SS  HH:MM:SS  matchup-name
#   00:15:30  00:42:10  r1-vs-jinx-aggro
#   1:05:00   1:30:00   r2-vs-yasuo-control
#
# Default mode downloads ONLY the requested sections via yt-dlp (fast, small).
# Pass --whole to download the entire VOD once and cut locally (useful for many clips).

set -euo pipefail

usage() {
  sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
  exit 1
}

URL=""
CLIPS_FILE=""
OUT_DIR="./clips"
QUALITY="720"
WHOLE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out)     OUT_DIR="$2"; shift 2 ;;
    --quality) QUALITY="$2"; shift 2 ;;
    --whole)   WHOLE=1; shift ;;
    -h|--help) usage ;;
    *)
      if [[ -z "$URL" ]]; then URL="$1"
      elif [[ -z "$CLIPS_FILE" ]]; then CLIPS_FILE="$1"
      else echo "unexpected arg: $1" >&2; usage
      fi
      shift ;;
  esac
done

[[ -z "$URL" || -z "$CLIPS_FILE" ]] && usage
[[ ! -f "$CLIPS_FILE" ]] && { echo "clips file not found: $CLIPS_FILE" >&2; exit 1; }

command -v yt-dlp >/dev/null || { echo "yt-dlp not found. Run ./setup.sh first." >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo "ffmpeg not found. Run ./setup.sh first." >&2; exit 1; }

mkdir -p "$OUT_DIR"

# yt-dlp format: best video <= QUALITY height + best audio, prefer mp4-compatible.
FORMAT="bv*[height<=${QUALITY}][vcodec~='^(avc1|h264)']+ba[acodec~='^(mp4a|aac)']/bv*[height<=${QUALITY}]+ba/best[height<=${QUALITY}]"

normalize_ts() {
  # Pad H:MM:SS to HH:MM:SS for ffmpeg friendliness.
  local ts="$1"
  case "$ts" in
    ?:??:??) echo "0$ts" ;;
    *) echo "$ts" ;;
  esac
}

parse_clips() {
  # Emits "start|end|name" per non-blank, non-comment line.
  grep -vE '^\s*(#|$)' "$CLIPS_FILE" | awk '{ printf "%s|%s|", $1, $2; for (i=3;i<=NF;i++) printf "%s%s", $i, (i<NF?"-":"\n") }'
}

ensure_phone_friendly() {
  # If the source isn't H.264/AAC, transcode in place; otherwise stream-copy.
  local in="$1" out="$2"
  local v_codec a_codec
  v_codec=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of default=nw=1:nk=1 "$in" 2>/dev/null || echo "")
  a_codec=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=nw=1:nk=1 "$in" 2>/dev/null || echo "")

  if [[ "$v_codec" == "h264" && ( "$a_codec" == "aac" || "$a_codec" == "mp4a" ) ]]; then
    ffmpeg -hide_banner -loglevel error -y -i "$in" -c copy -movflags +faststart "$out"
  else
    ffmpeg -hide_banner -loglevel error -y -i "$in" \
      -c:v libx264 -preset veryfast -crf 22 \
      -c:a aac -b:a 128k \
      -movflags +faststart "$out"
  fi
}

if [[ $WHOLE -eq 1 ]]; then
  echo "==> Downloading full VOD (one-time)…"
  TMP_DL="$(mktemp -d)"
  trap 'rm -rf "$TMP_DL"' EXIT
  yt-dlp -f "$FORMAT" --merge-output-format mp4 -o "$TMP_DL/full.%(ext)s" "$URL"
  FULL=$(ls "$TMP_DL"/full.* | head -1)
  echo "==> Cutting clips locally from $FULL"
  while IFS='|' read -r start end name; do
    [[ -z "$name" ]] && continue
    start=$(normalize_ts "$start"); end=$(normalize_ts "$end")
    tmp_clip="$TMP_DL/${name}.mp4"
    final="$OUT_DIR/${name}.mp4"
    echo "  - ${name}  [${start} → ${end}]"
    # Re-encode to ensure clean cuts at non-keyframes; phone-friendly output.
    ffmpeg -hide_banner -loglevel error -y -ss "$start" -to "$end" -i "$FULL" \
      -c:v libx264 -preset veryfast -crf 22 \
      -c:a aac -b:a 128k \
      -movflags +faststart "$final"
  done < <(parse_clips)
else
  echo "==> Downloading only the requested sections…"
  while IFS='|' read -r start end name; do
    [[ -z "$name" ]] && continue
    start=$(normalize_ts "$start"); end=$(normalize_ts "$end")
    raw="$OUT_DIR/.${name}.raw.mp4"
    final="$OUT_DIR/${name}.mp4"
    echo "  - ${name}  [${start} → ${end}]"
    yt-dlp \
      -f "$FORMAT" \
      --merge-output-format mp4 \
      --download-sections "*${start}-${end}" \
      --force-keyframes-at-cuts \
      -o "$raw" \
      "$URL"
    # yt-dlp may emit .mkv when codecs don't fit mp4; find whatever it wrote.
    actual=$(ls "$OUT_DIR"/.${name}.raw.* 2>/dev/null | head -1)
    ensure_phone_friendly "$actual" "$final"
    rm -f "$OUT_DIR"/.${name}.raw.*
  done < <(parse_clips)
fi

echo
echo "==> Done. Clips in: $OUT_DIR"
ls -lh "$OUT_DIR"/*.mp4 2>/dev/null || true
