#!/usr/bin/env bash
# setup.sh — install yt-dlp and ffmpeg.
# Works on macOS (Homebrew) and Debian/Ubuntu Linux.

set -euo pipefail

have() { command -v "$1" >/dev/null 2>&1; }

if [[ "$(uname)" == "Darwin" ]]; then
  have brew || {
    echo "Install Homebrew first: https://brew.sh" >&2
    exit 1
  }
  echo "==> Installing yt-dlp and ffmpeg via Homebrew"
  brew install yt-dlp ffmpeg
  echo "==> Installing anthropic Python SDK (for auto-detection)"
  python3 -m pip install --user --upgrade anthropic
elif have apt-get; then
  echo "==> Installing yt-dlp and ffmpeg via apt"
  sudo apt-get update
  sudo apt-get install -y ffmpeg python3-pip
  # yt-dlp moves fast; pip gets the latest, which matters for YouTube changes.
  python3 -m pip install --user --upgrade yt-dlp anthropic
  echo "Make sure ~/.local/bin is on your PATH."
else
  echo "Unsupported OS. Install yt-dlp and ffmpeg manually:" >&2
  echo "  https://github.com/yt-dlp/yt-dlp#installation" >&2
  echo "  https://ffmpeg.org/download.html" >&2
  exit 1
fi

echo
echo "==> Versions:"
yt-dlp --version
ffmpeg -version | head -1
