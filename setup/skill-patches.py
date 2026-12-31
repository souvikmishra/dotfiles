#!/usr/bin/env python3
"""Small local fixes to third-party skills. Safe to run again; run it after updating skills.

motionmaxxing: scripts/look.py crashes when ffmpeg has no drawtext filter (Homebrew's plain
ffmpeg). It only uses drawtext to print timecodes on contact sheets, so skip them instead of
installing ffmpeg-full.
"""
import pathlib
import sys

LOOK = pathlib.Path.home() / ".claude/skills/motionmaxxing/scripts/look.py"
OLD = "def drawtext_filter(font):\n    if not font:\n"
NEW = (
    "def drawtext_filter(font):\n"
    '    if not font or " drawtext " not in ff(["-filters"], check=False).stdout:\n'
)

if not LOOK.exists():
    print("  motionmaxxing is not installed, nothing to patch")
    sys.exit(0)
text = LOOK.read_text()
if NEW in text:
    print("  ok    motionmaxxing look.py already patched")
elif text.count(OLD) == 1:
    LOOK.write_text(text.replace(OLD, NEW))
    print("  patched motionmaxxing look.py")
else:
    print("  ! motionmaxxing look.py changed upstream. Check if the drawtext patch is still needed.")
    sys.exit(1)
