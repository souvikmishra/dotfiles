#!/usr/bin/env python3
"""Register the hooks from the `claude` stow package in ~/.claude/settings.json.

settings.json is not in this repo (it holds tokens and machine settings), so this
merges only the hook entries. Existing hooks are never changed or removed.
  python3 setup/claude-hooks.py          add any missing hook
  python3 setup/claude-hooks.py --check  exit 1 and list missing hooks (doctor.sh)
"""
import json
import os
import sys

HOOKS = [  # (event, matcher or None, script in ~/.claude/hooks, command)
    ("PreToolUse", "Bash", "block-unsigned-git.sh", 'bash "$HOME/.claude/hooks/block-unsigned-git.sh"'),
    ("PostToolUse", "Bash", "pr-shepherd-reminder.sh", 'bash "$HOME/.claude/hooks/pr-shepherd-reminder.sh"'),
    ("Stop", None, "ui-check-gate.py", 'python3 "$HOME/.claude/hooks/ui-check-gate.py"'),
]

path = os.path.expanduser("~/.claude/settings.json")
settings = json.load(open(path)) if os.path.exists(path) else {}
hooks = settings.setdefault("hooks", {})


def registered(event, script):
    return any(
        script in h.get("command", "")
        for group in hooks.get(event, [])
        for h in group.get("hooks", [])
    )


missing = [h for h in HOOKS if not registered(h[0], h[2])]
if "--check" in sys.argv:
    for event, _, script, _ in missing:
        print(f"{event}: {script}")
    sys.exit(1 if missing else 0)

for event, matcher, script, cmd in missing:
    group = {"hooks": [{"type": "command", "command": cmd, "timeout": 5}]}
    if matcher:
        group = {"matcher": matcher, **group}
    hooks.setdefault(event, []).append(group)
    print(f"  added {event} hook: {script}")
if missing:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
        f.write("\n")
else:
    print("  all hooks already registered")
