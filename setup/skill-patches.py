#!/usr/bin/env python3
"""Small local fixes to third-party skills. Safe to run again; run it after updating skills.

motionmaxxing: scripts/look.py needs ffmpeg's drawtext filter to print timecodes on contact
sheets, and Homebrew's plain ffmpeg does not have it. Use the copy from ffmpeg-static.sh when
it is there, and skip the timecodes instead of crashing when no drawtext is available.
"""
import pathlib
import sys

LOOK = pathlib.Path.home() / ".claude/skills/motionmaxxing/scripts/look.py"
PATCHES = [
    (
        'def ff(args, check=True):\n    r = subprocess.run(["ffmpeg", ',
        "def ff(args, check=True):\n"
        '    static = os.path.expanduser("~/.local/opt/ffmpeg-static/ffmpeg")\n'
        '    r = subprocess.run([static if os.path.exists(static) else "ffmpeg", ',
    ),
    (
        "def drawtext_filter(font):\n    if not font:\n",
        "def drawtext_filter(font):\n"
        '    if not font or " drawtext " not in ff(["-filters"], check=False).stdout:\n',
    ),
]

if not LOOK.exists():
    print("  motionmaxxing is not installed, nothing to patch")
    sys.exit(0)
text = LOOK.read_text()
for old, new in PATCHES:
    if new in text:
        continue
    if text.count(old) != 1:
        print("  ! motionmaxxing look.py changed upstream. Check if these patches are still needed.")
        sys.exit(1)
    text = text.replace(old, new)
if text == LOOK.read_text():
    print("  ok    motionmaxxing look.py already patched")
else:
    LOOK.write_text(text)
    print("  patched motionmaxxing look.py")
