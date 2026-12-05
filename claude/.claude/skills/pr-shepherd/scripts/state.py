#!/usr/bin/env python3
"""Per-PR state for pr-shepherd, kept in ~/.cache/pr-shepherd/<owner>__<repo>/pr-<n>/state.json.

Usage: python3 state.py <owner/repo> <pr> <command> [args]
  dir                      print the PR's working dir (state.json lives here, worktree goes in ./wt)
  init [--pushed-now]      create state (keeps existing); --pushed-now starts the bot settle window
  pushed                   record a push just happened (restarts settle window)
  handled <id>...          mark top-level review / issue comment ids as dealt with
  round                    increment fix-round counter, print "<round>/<max>"
  reported <fingerprint> <phase>   record what was acted on/notified; READY resets the round counter
  set <key> <json-value>   e.g. set settle_minutes 15 ; set ignore_authors '["sonarcloud[bot]"]'
  show                     print state
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify import default_state  # noqa: E402


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    repo, pr, cmd, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    d = os.path.expanduser(f"~/.cache/pr-shepherd/{repo.replace('/', '__')}/pr-{pr}")
    path = os.path.join(d, "state.json")
    if cmd == "dir":
        print(d); return
    os.makedirs(d, exist_ok=True)
    try:
        st = {**default_state(), **json.load(open(path))}
        existed = True
    except FileNotFoundError:
        st, existed = default_state(), False

    if cmd == "init":
        if "--pushed-now" in args or not existed:
            st["last_push_at"] = now_iso() if "--pushed-now" in args else st["last_push_at"]
    elif cmd == "pushed":
        st["last_push_at"] = now_iso()
    elif cmd == "handled":
        st["handled"] = sorted(set(st["handled"]) | set(args))
    elif cmd == "round":
        st["round"] += 1
        print(f'{st["round"]}/{st["max_rounds"]}')
    elif cmd == "reported":
        st["last_reported"] = args[0]
        if len(args) > 1:
            st["last_phase"] = args[1]
            if args[1] == "READY":
                st["round"] = 0
    elif cmd == "set":
        st[args[0]] = json.loads(args[1])
    elif cmd != "show":
        sys.exit(f"unknown command {cmd}")

    tmp = path + ".tmp"
    json.dump(st, open(tmp, "w"), indent=2)
    os.replace(tmp, path)
    if cmd == "show":
        print(json.dumps(st, indent=2))


if __name__ == "__main__":
    main()
