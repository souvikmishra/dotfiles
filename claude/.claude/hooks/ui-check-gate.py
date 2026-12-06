#!/usr/bin/env python3
"""Stop hook: if this turn edited UI files but ran no UI check skill, ask Claude to run one.

Blocks the stop at most once per turn (Claude Code sets stop_hook_active on the retry),
so a tiny copy edit costs one sentence ("no checks needed: text-only change").
Rules it points to: "Pick skills by situation" in ~/.claude/CLAUDE.md.
"""
import json
import os
import re
import sys

UI_EXT = (".tsx", ".jsx", ".css", ".scss", ".html", ".vue", ".svelte")
# Tests, generated output and docs/mockup pages aren't product UI.
SKIP = re.compile(
    r"(/node_modules/|/tests?/|/e2e/|/__tests__/|\.test\.|\.spec\.|/dist/|/build/|/\.next/"
    r"|/test-results/|/playwright-report/|/docs/|/design/reviews/|/\.claude/)"
)
CHECKS = {
    "baseline-ui",
    "fixing-accessibility",
    "fixing-motion-performance",
    "fixing-metadata",
    "improve-ui",
}
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def is_real_user_message(e):
    """A message the human typed (not a tool result, not injected skill/system text)."""
    if e.get("type") != "user" or e.get("isMeta") or e.get("isSidechain"):
        return False
    c = (e.get("message") or {}).get("content")
    if isinstance(c, str):
        return True
    if isinstance(c, list):
        return any(isinstance(x, dict) and x.get("type") == "text" for x in c) and not any(
            isinstance(x, dict) and x.get("type") == "tool_result" for x in c
        )
    return False


def skill_name(s):
    return (s or "").split(":")[-1].strip().lstrip("/")


def analyze(entries):
    """Return (ui_files_edited_this_turn, checks_run_this_turn)."""
    start = 0
    for i, e in enumerate(entries):
        if is_real_user_message(e):
            start = i
    files, checks = [], set()
    for e in entries[start:]:
        c = (e.get("message") or {}).get("content")
        if e.get("type") == "user":
            # A typed /baseline-ui counts as running the check.
            text = c if isinstance(c, str) else " ".join(
                x.get("text", "") for x in (c or []) if isinstance(x, dict)
            )
            for m in re.finditer(r"<command-name>/?([\w:-]+)</command-name>", text or ""):
                checks.add(skill_name(m.group(1)))
            continue
        if e.get("type") != "assistant" or not isinstance(c, list):
            continue
        for x in c:
            if not isinstance(x, dict) or x.get("type") != "tool_use":
                continue
            inp = x.get("input") or {}
            if x.get("name") == "Skill":
                checks.add(skill_name(inp.get("skill")))
            elif x.get("name") in EDIT_TOOLS:
                p = inp.get("file_path") or inp.get("notebook_path") or ""
                if p.endswith(UI_EXT) and not SKIP.search(p) and p not in files:
                    files.append(p)
    return files, checks & CHECKS


def decide(payload, entries):
    if payload.get("stop_hook_active"):
        return None
    files, checks = analyze(entries)
    if not files or checks:
        return None
    names = ", ".join(os.path.basename(f) for f in files[:6]) + (" …" if len(files) > 6 else "")
    return {
        "decision": "block",
        "reason": (
            f"UI files changed this turn: {names}. Before finishing, run the matching checks from "
            "'Pick skills by situation' in ~/.claude/CLAUDE.md (baseline-ui for Tailwind/React UI; "
            "fixing-accessibility if controls, forms or dialogs changed; fixing-motion-performance if "
            "animation changed; fixing-metadata if a page or route was added). If none apply, say so "
            "in one line and why."
        ),
    }


def main():
    try:
        payload = json.load(sys.stdin)
        entries = []
        with open(os.path.expanduser(payload.get("transcript_path", ""))) as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    pass
    except Exception:
        return 0  # never break a session over a hook problem
    out = decide(payload, entries)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
