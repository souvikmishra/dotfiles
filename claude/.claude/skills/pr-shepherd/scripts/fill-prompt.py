#!/usr/bin/env python3
"""Fill references/fixer-prompt.md from a watcher result, so no slot is ever missed.

Usage: python3 fill-prompt.py <watcher-result.json|-> <user_cwd> [--decisions "<user's answers>"]
Prints the ready-to-send Agent prompt.
"""
import json
import os
import re
import sys

skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    decisions = "none"
    if "--decisions" in args:
        i = args.index("--decisions")
        decisions = args[i + 1]
        del args[i:i + 2]
    src, user_cwd = args
    raw = sys.stdin.read() if src == "-" else open(src).read()
    result = json.loads(raw[: raw.rindex("}") + 1])  # tolerate trailing lines like "[exited with code 0]"
    repo = re.match(r"https://github\.com/([^/]+/[^/]+)/pull/", result["url"]).group(1)

    template = open(os.path.join(skill_dir, "references", "fixer-prompt.md")).read()
    template = template.split("\n---\n", 1)[1]
    slots = {"pr": str(result["pr"]), "repo": repo, "head": result["head"], "base": result["base"],
             "skill_dir": skill_dir, "user_cwd": os.path.abspath(os.path.expanduser(user_cwd)),
             "user_decisions": decisions, "items": json.dumps(result["items"], indent=1)}
    for k, v in slots.items():
        template = template.replace("{" + k + "}", v)
    leftover = re.findall(r"\{(pr|repo|head|base|skill_dir|user_cwd|user_decisions|items)\}", template)
    if leftover:
        sys.exit(f"unfilled slots: {leftover}")
    print(template.strip())


if __name__ == "__main__":
    main()
