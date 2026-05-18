# Riftbound VOD → Phone Clips

Workflow for turning a 4-hour YouTube VOD into per-matchup MP4 clips you can watch offline on your phone.

## One-time setup

```bash
cd vods
./setup.sh        # installs yt-dlp, ffmpeg, anthropic SDK
chmod +x clip-vod.sh auto-clip.sh setup.sh
```

For auto-detection (recommended), set your Anthropic key:
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Fully automatic (just give it the link)

```bash
./auto-clip.sh "https://youtu.be/VIDEO_ID"
```

This figures out the matches for you. Under the hood:

1. **YouTube chapters first** — if the VOD has chapter markers (most tournament VODs do), each chapter becomes a clip. Free, perfect.
2. **Otherwise, transcript + Claude** — pulls the auto-subtitles and asks Claude (Haiku, ~$0.05 per 4h VOD) to identify matches from commentary cues like "game one", "GG", "next up", deck intros, etc.

It writes `auto-clips.txt` and then immediately runs the clipper. Add `--review` if you want to eyeball/edit the timestamps before clipping kicks off:

```bash
./auto-clip.sh "https://youtu.be/VIDEO_ID" --review
```

Caveats: auto-detection is a best-effort heuristic. If the VOD has no chapters and no captions (rare), or the commentary doesn't clearly mark match boundaries, you'll need to fall back to the manual flow below. Always sanity-check the generated file once or twice until you trust it.

## Manual (you provide the timestamps)

1. Watch enough of the VOD (or skim the chapters/timestamps in the description) to jot down where each matchup starts and ends.
2. Copy `example-clips.txt` to e.g. `tournament-2026-05-18.txt` and fill in your timestamps:

   ```
   00:08:15  00:35:42  r1-game1-jinx-vs-yasuo
   01:15:00  01:45:00  r2-game1-viktor-vs-ahri
   ```

3. Run:

   ```bash
   ./clip-vod.sh "https://youtu.be/VIDEO_ID" tournament-2026-05-18.txt --out ./clips
   ```

   The default mode uses `yt-dlp --download-sections`, which streams **only the requested ranges** — so a 4h VOD with three 30-min matchups downloads roughly 90 minutes of footage, not 4 hours.

4. Output is `clips/<matchup-name>.mp4`, H.264 + AAC, `+faststart` for instant playback on iOS/Android.

### Flags

- `--quality 720` (default) — `480`, `720`, or `1080`. 720p is the sweet spot for phone screens vs. file size on a plane.
- `--out DIR` — where to put the clips.
- `--whole` — download the entire VOD once, then cut clips locally. Use this if you're making 5+ clips from the same VOD (it'll cost more disk and bandwidth up front but won't re-stream overlapping sections).

## Getting clips onto your phone

Pick whichever is least painful:

- **iPhone, AirDrop** — drag clips from Finder to your phone. Lands in Files / Photos.
- **iPhone, no Mac** — install [VLC](https://apps.apple.com/app/vlc-for-mobile/id650377962) or [Infuse](https://firecore.com/infuse), enable "Sharing via Wi-Fi" in VLC, drag clips into the browser UI. Or drop them in iCloud Drive / Google Drive and "Make Available Offline" before takeoff.
- **Android** — `adb push clips/*.mp4 /sdcard/Movies/` over USB, or upload to Google Drive and pin for offline.

Verify offline playback **before** you fly: enable airplane mode and open one clip in your video app of choice.

## Tips

- Use a permanent `clips.txt` per tournament so you can re-run if you tweak timestamps.
- For VODs with chapter markers, run `yt-dlp --print "%(chapters)j" <url>` to dump chapter timestamps as JSON, then translate them into a clip list.
- If a clip starts/ends slightly off, the cuts use `--force-keyframes-at-cuts` so they're frame-accurate; bump the timestamps by a few seconds and re-run just that line.
- To regenerate just the clip list without re-clipping: `python3 auto-detect.py <url> -o my-clips.txt`.
