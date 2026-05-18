#!/usr/bin/env python3
"""auto-detect.py — figure out match boundaries in a YouTube VOD.

Strategy:
  1. If the VOD has YouTube chapters, use them (most tournament VODs do).
  2. Otherwise, pull the auto-subtitle transcript and ask Claude to identify
     matches from commentary cues ("game one", "GG", "next up", etc.).

Output is a clips file compatible with clip-vod.sh:
    HH:MM:SS  HH:MM:SS  matchup-name
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:80] or "clip"


def run_ytdlp(args: list[str]) -> str:
    return subprocess.run(
        ["yt-dlp", *args], check=True, capture_output=True, text=True
    ).stdout


def get_chapters(url: str) -> list[dict] | None:
    try:
        out = run_ytdlp(["--print", "%(chapters)j", "--skip-download", url]).strip()
    except subprocess.CalledProcessError:
        return None
    if not out or out in ("null", "NA"):
        return None
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, list) and data else None


def get_video_title(url: str) -> str:
    try:
        return run_ytdlp(["--print", "%(title)s", "--skip-download", url]).strip()
    except subprocess.CalledProcessError:
        return ""


VTT_TIME = re.compile(r"^(\d{2}):(\d{2}):(\d{2})\.\d{3} --> ")


def parse_vtt(path: Path) -> list[tuple[int, str]]:
    entries: list[tuple[int, str]] = []
    current_start: int | None = None
    last_text = ""
    for raw in path.read_text(errors="ignore").splitlines():
        m = VTT_TIME.match(raw)
        if m:
            current_start = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
            continue
        if current_start is None or not raw.strip():
            continue
        if raw.startswith(("WEBVTT", "NOTE", "Kind:", "Language:")):
            continue
        text = re.sub(r"<[^>]+>", "", raw)
        text = re.sub(r"^\[[^\]]+\]\s*", "", text).strip()
        if text and text != last_text:
            entries.append((current_start, text))
            last_text = text
    return entries


def get_transcript(url: str) -> list[tuple[int, str]] | None:
    with tempfile.TemporaryDirectory() as tmp:
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "--write-auto-subs",
                    "--sub-lang", "en",
                    "--sub-format", "vtt",
                    "--skip-download",
                    "-o", f"{tmp}/sub.%(ext)s",
                    url,
                ],
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as e:
            print(f"yt-dlp failed: {e.stderr.decode(errors='ignore')}", file=sys.stderr)
            return None
        vtt = next(Path(tmp).glob("sub*.vtt"), None)
        if not vtt:
            return None
        return parse_vtt(vtt)


def chapters_to_clips(chapters: list[dict]) -> list[dict]:
    return [
        {
            "start": fmt_ts(c["start_time"]),
            "end": fmt_ts(c["end_time"]),
            "name": slugify(c.get("title", "clip")),
        }
        for c in chapters
    ]


PROMPT = """\
Video title: {title}

Transcript (auto-generated, timestamps in HH:MM:SS):
{transcript}

Identify each distinct match in this TCG tournament VOD. A best-of-N series
counts as ONE match. Look for cues like:
  - explicit announcements ("game one", "next match", "round two")
  - player/deck introductions
  - "GG", "wins the match", "moving on"
  - transitions, casters resetting

Output ONLY a JSON array. Each element:
  {{"start": "HH:MM:SS", "end": "HH:MM:SS", "name": "slug-with-dashes"}}

Be slightly generous on start (a few seconds before commentary kicks off) and
on end (a few seconds after the final GG). Names should be short, descriptive
slugs like "r1-jinx-aggro-vs-yasuo-control" or "semifinals-game1". JSON only,
no prose, no markdown fences.
"""


def detect_with_claude(transcript: list[tuple[int, str]], title: str) -> list[dict] | None:
    try:
        import anthropic
    except ImportError:
        print("anthropic SDK not installed. Run: pip install anthropic", file=sys.stderr)
        return None
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY not set in environment.", file=sys.stderr)
        return None

    lines = [f"[{fmt_ts(t)}] {txt}" for t, txt in transcript]
    body = PROMPT.format(title=title, transcript="\n".join(lines))

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=4096,
        system=(
            "You analyze TCG tournament VOD transcripts to identify match "
            "boundaries from commentary. Output ONLY valid JSON."
        ),
        messages=[{"role": "user", "content": body}],
    )
    text = msg.content[0].text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        clips = json.loads(text)
    except json.JSONDecodeError as e:
        print(f"Claude returned non-JSON: {e}\n{text[:400]}…", file=sys.stderr)
        return None
    return clips


def write_clips_file(clips: list[dict], out_path: Path, source: str) -> None:
    with out_path.open("w") as f:
        f.write(f"# Auto-generated clip list (source: {source}).\n")
        f.write("# Review and edit before running clip-vod.sh.\n")
        f.write("# Format: START_TIME  END_TIME  matchup-name\n\n")
        for c in clips:
            f.write(f"{c['start']}  {c['end']}  {c['name']}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", help="YouTube URL")
    ap.add_argument("-o", "--out", default="auto-clips.txt", help="Output clips file")
    ap.add_argument("--no-llm", action="store_true", help="Use chapters only; don't call Claude")
    ap.add_argument("--force-llm", action="store_true", help="Skip chapters; always use Claude")
    args = ap.parse_args()

    source = ""
    clips: list[dict] | None = None

    if not args.force_llm:
        print("==> Checking for YouTube chapters…", file=sys.stderr)
        chapters = get_chapters(args.url)
        if chapters:
            print(f"    Found {len(chapters)} chapters.", file=sys.stderr)
            clips = chapters_to_clips(chapters)
            source = "youtube-chapters"

    if clips is None:
        if args.no_llm:
            print("No chapters and --no-llm set. Provide timestamps manually.", file=sys.stderr)
            return 1
        print("==> Fetching auto-subtitles…", file=sys.stderr)
        transcript = get_transcript(args.url)
        if not transcript:
            print("No transcript available. Provide timestamps manually.", file=sys.stderr)
            return 1
        print(f"    {len(transcript)} caption lines. Asking Claude to find matches…", file=sys.stderr)
        title = get_video_title(args.url)
        clips = detect_with_claude(transcript, title)
        if not clips:
            return 1
        source = "claude-from-transcript"

    out = Path(args.out)
    write_clips_file(clips, out, source)
    print(f"==> Wrote {len(clips)} clips to {out}", file=sys.stderr)
    print(f"    Review/edit it, then run:", file=sys.stderr)
    print(f"      ./clip-vod.sh '{args.url}' {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
