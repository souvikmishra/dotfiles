#!/usr/bin/env bash
# One extra ffmpeg with the drawtext filter, which Homebrew's plain ffmpeg leaves out.
# Only motionmaxxing's film checker uses it (see skill-patches.py). It is not on PATH.
# Signed, notarized build from https://ffmpeg.martin-riedl.de. Homebrew does not update it:
# to update, change URL and SHA below and run this again.
set -euo pipefail

URL="https://ffmpeg.martin-riedl.de/download/macos/arm64/1795207104_9.1/ffmpeg.zip"
SHA="1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1"
DEST="$HOME/.local/opt/ffmpeg-static"

[ "$(uname -m)" = arm64 ] || { echo "  not Apple Silicon, skipped"; exit 0; }
if [ -x "$DEST/ffmpeg" ] && [ "$(cat "$DEST/zip.sha256" 2>/dev/null)" = "$SHA" ]; then
  echo "  ok    $DEST/ffmpeg"; exit 0
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "$URL" -o "$tmp/ffmpeg.zip"
echo "$SHA  $tmp/ffmpeg.zip" | shasum -a 256 -c - >/dev/null || { echo "  ! checksum mismatch, not installed"; exit 1; }
unzip -q "$tmp/ffmpeg.zip" ffmpeg -d "$tmp"
mkdir -p "$DEST"
mv -f "$tmp/ffmpeg" "$DEST/ffmpeg"
echo "$SHA" > "$DEST/zip.sha256"
echo "  installed $DEST/ffmpeg"
