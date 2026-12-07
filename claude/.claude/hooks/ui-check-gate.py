#!/usr/bin/env python3
"""Stop hook: if this turn edited product UI files but ran no UI check skill, ask Claude to run one.

Blocks the stop at most once per turn (Claude Code sets stop_hook_active on the retry),
so a tiny copy edit costs one sentence ("no checks needed: text-only change").
Claude Code shows a block as "Stop hook blocking error"; it is a reminder, not a failure.
Rules it points to: "Pick skills by situation" in ~/.claude/CLAUDE.md.

Counts:
- edits by this session and by its subagents during this turn
  (subagent transcripts live in <session>/subagents/*.jsonl)
- only files inside the project: the git repo root of where the session was launched or
  of the current cwd, so scratch files in /tmp, ~/.claude/plans and other repos don't count
Ignores tests, generated output, and non-product folders at the project root
(docs, design, outputs, evidence, mockups, plans, scratch...).
"""
import glob
import json
import os
import re
import subprocess
import sys

UI_EXT = (".tsx", ".jsx", ".css", ".scss", ".html", ".vue", ".svelte")
# Anywhere in the path: tests and generated output aren't product UI.
SKIP = re.compile(
    r"(/node_modules/|/tests?/|/e2e/|/__tests__/|\.test\.|\.spec\.|\.stories\.|/dist/|/build/|/\.next/"
    r"|/test-results/|/playwright-report/|/\.claude/)"
)
# First folder inside the project: places for docs, reviews, briefs and evidence, not the product.
NON_PRODUCT_ROOTS = {
    "docs", "design", "outputs", "evidence", "mockups", "mocks", "plans", "scratch",
    "tmp", "notes", "reports", "site-drafts", ".github",
}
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


def project_root(cwd):
    """The git repo root of cwd (Claude may have cd'd into a subfolder), else cwd itself."""
    if not cwd:
        return None
    try:
        out = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=2,
        )
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return cwd


def is_product_ui(path, roots):
    """True for a UI file inside one of the project roots and not in a non-product folder."""
    if not path.endswith(UI_EXT) or SKIP.search(path):
        return False
    roots = [r for r in (roots or []) if r]
    if not roots:
        return True
    real = os.path.realpath(path)
    for root in roots:
        root = os.path.realpath(root)
        if real != root and real.startswith(root + os.sep):
            if os.path.relpath(real, root).split(os.sep)[0] not in NON_PRODUCT_ROOTS:
                return True
    return False  # outside the project (/tmp, plans, another repo) or in docs/outputs/...


def turn_start(entries):
    start = 0
    for i, e in enumerate(entries):
        if is_real_user_message(e):
            start = i
    return start


def scan(entries, roots, files, checks):
    """Add product UI files edited and check skills run in these entries."""
    for e in entries:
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
                if is_product_ui(p, roots) and p not in files:
                    files.append(p)


def analyze(entries, roots=None, subagent_entries=()):
    """Return (product UI files edited this turn, check skills run this turn)."""
    start = turn_start(entries)
    since = entries[start].get("timestamp", "") if entries else ""
    files, checks = [], set()
    scan(entries[start:], roots, files, checks)
    scan([e for e in subagent_entries if e.get("timestamp", "") >= since], roots, files, checks)
    return files, checks & CHECKS


def decide(payload, entries, subagent_entries=()):
    if payload.get("stop_hook_active"):
        return None
    # The project is where the session was launched and where Claude is now (it may have
    # cd'd into a subfolder, even into a nested repo).
    launch = next((e.get("cwd") for e in entries if e.get("cwd")), None)
    roots = {project_root(launch), project_root(payload.get("cwd"))}
    files, checks = analyze(entries, roots, subagent_entries)
    if not files or checks:
        return None
    names = ", ".join(os.path.basename(f) for f in files[:6]) + (" …" if len(files) > 6 else "")
    return {
        "decision": "block",
        "reason": (
            f"Reminder, not a failure: product UI files changed this turn ({names}). Before finishing, "
            "run the matching checks from 'Pick skills by situation' in ~/.claude/CLAUDE.md "
            "(baseline-ui for Tailwind/React UI; fixing-accessibility if controls, forms or dialogs "
            "changed; fixing-motion-performance if animation changed; fixing-metadata if a page or "
            "route was added). If none apply, say so in one line and why."
        ),
    }


def read_jsonl(path):
    out = []
    with open(path) as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def main():
    try:
        payload = json.load(sys.stdin)
        tpath = os.path.expanduser(payload.get("transcript_path", ""))
        entries = read_jsonl(tpath)
        sub = []
        for p in glob.glob(os.path.join(tpath[: -len(".jsonl")], "subagents", "*.jsonl")):
            sub.extend(read_jsonl(p))
    except Exception:
        return 0  # never break a session over a hook problem
    out = decide(payload, entries, sub)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
