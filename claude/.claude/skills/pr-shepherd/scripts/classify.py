#!/usr/bin/env python3
"""Turn a PR snapshot (from pr-state.sh) + local state into one phase and the items to act on.

Usage: python3 classify.py <snapshot.json|-> <state.json>
Prints JSON: {phase, changed, fingerprint, head_sha, items{conflict, ci_failed, review}, waiting_on, ...}
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone

AGENT_MARKER = "\U0001F916"  # every reply the agent posts starts with this; the user's own comments don't

FAILED_CONCLUSIONS = {"FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}
FAILED_STATES = {"FAILURE", "ERROR"}
PENDING_STATES = {"PENDING", "EXPECTED"}
DEFAULT_IGNORE = ["vercel[bot]", "vercel", "netlify[bot]", "netlify", "codecov[bot]", "codecov",
                  "changeset-bot[bot]", "changeset-bot", "cloudflare-workers-and-pages[bot]"]
BOT_LOGINS = {"copilot-pull-request-reviewer", "copilot", "coderabbitai", "github-actions"}
# "@greptile-apps", "@coderabbitai review", "/gemini review": commands that summon a bot, not feedback
BOT_COMMAND = re.compile(r"^[@/][\w.-]+(\[bot\])?( [\w -]{0,40})?$")


def default_state():
    return {
        "handled": [],            # ids of top-level reviews / issue comments already dealt with
        "round": 0,               # fix rounds since last READY
        "max_rounds": 5,
        "settle_minutes": 10,     # after a push, give review bots this long before calling it READY
        "last_push_at": None,
        "last_reported": None,    # fingerprint the main agent already acted on / notified about
        "ignore_authors": list(DEFAULT_IGNORE),
    }


def parse_ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if s else None


def is_bot(author):
    if not author:
        return True  # deleted ("ghost") accounts: treat like a bot, never wait on them
    login = (author.get("login") or "").lower()
    return author.get("__typename") == "Bot" or login.endswith("[bot]") or login in BOT_LOGINS


def is_agent(author, body, viewer):
    return bool(author) and author.get("login") == viewer and (body or "").lstrip().startswith(AGENT_MARKER)


def login(author):
    return (author or {}).get("login") or "ghost"


def checks(pr):
    nodes = pr["commits"]["nodes"]
    rollup = nodes[-1]["commit"].get("statusCheckRollup") if nodes else None
    failed, pending = [], []
    for c in ((rollup or {}).get("contexts") or {}).get("nodes") or []:
        if c.get("__typename") == "StatusContext":
            name, url = c.get("context"), c.get("targetUrl")
            if c.get("state") in FAILED_STATES:
                failed.append({"name": name, "url": url, "run_id": None, "required": c.get("isRequired")})
            elif c.get("state") in PENDING_STATES:
                pending.append(name)
        else:
            name, url = c.get("name"), c.get("detailsUrl")
            if c.get("status") != "COMPLETED":
                pending.append(name)
            elif c.get("conclusion") in FAILED_CONCLUSIONS:
                run = ((c.get("checkSuite") or {}).get("workflowRun") or {}).get("databaseId")
                failed.append({"name": name, "url": url, "run_id": run, "required": c.get("isRequired")})
    return failed, pending


def review_items(pr, viewer, state):
    items, awaiting_humans = [], []
    handled, ignore = set(state.get("handled", [])), set(state.get("ignore_authors", []))

    for t in pr["reviewThreads"]["nodes"]:
        cs = t["comments"]["nodes"]
        if t["isResolved"] or not cs:
            continue
        opener, last = cs[0], cs[-1]
        # "<thread>:<comment>" in handled = fixer saw this exact latest comment and chose not to reply (e.g. "thanks!")
        if is_agent(last.get("author"), last.get("body"), viewer) or f'{t["id"]}:{last.get("id")}' in handled:
            if not is_bot(opener.get("author")):
                awaiting_humans.append(f"{login(opener.get('author'))} to resolve thread {opener.get('url')}")
            continue
        items.append({
            "kind": "thread", "id": t["id"], "thread_id": t["id"], "path": t.get("path"), "line": t.get("line"),
            "outdated": t.get("isOutdated", False), "from_bot": is_bot(opener.get("author")),
            "author": login(opener.get("author")), "url": opener.get("url"),
            "last_comment_id": last.get("id"),
            "comments": [{"author": login(c.get("author")), "body": c.get("body")} for c in cs],
        })

    for kind, nodes in (("review", pr["reviews"]["nodes"]), ("comment", pr["comments"]["nodes"])):
        for n in nodes:
            a, body = n.get("author"), (n.get("body") or "").strip()
            if not body or n["id"] in handled or login(a) in ignore or n.get("state") == "PENDING":
                continue
            if is_agent(a, body, viewer) or BOT_COMMAND.match(body):
                continue
            items.append({"kind": kind, "id": n["id"], "from_bot": is_bot(a), "author": login(a),
                          "url": n.get("url"), "state": n.get("state"), "body": body})
    return items, awaiting_humans


COMMIT_LINK = re.compile(r"/commit/([0-9a-f]{40})")


def stale_bot_reviews(pr, state):
    """Review bots whose latest review covers an older commit than the head.

    A bot's reviewed commit comes from its PR reviews (commit.oid) or, for bots that edit one
    summary comment in place (Greptile), the last /commit/<sha> link in that comment. Bots with
    neither signal are not review bots for this purpose. Ignored authors never count.
    """
    head = pr["headRefOid"]
    ignore = set(state.get("ignore_authors", [])) | set(DEFAULT_IGNORE)
    latest = {}  # bot login -> (timestamp, sha)
    for n in pr["reviews"]["nodes"]:
        a, oid = n.get("author"), ((n.get("commit") or {}).get("oid"))
        if oid and is_bot(a) and login(a) not in ignore:
            ts = n.get("submittedAt") or ""
            if ts >= latest.get(login(a), ("", ""))[0]:
                latest[login(a)] = (ts, oid)
    for n in pr["comments"]["nodes"]:
        a = n.get("author")
        shas = COMMIT_LINK.findall(n.get("body") or "")
        if shas and is_bot(a) and login(a) not in ignore:
            ts = n.get("updatedAt") or n.get("createdAt") or ""
            if ts >= latest.get(login(a), ("", ""))[0]:
                latest[login(a)] = (ts, shas[-1])
    return sorted(f"{b} last reviewed {sha[:8]}, head is {head[:8]}"
                  for b, (_, sha) in latest.items() if sha != head)


def fingerprint(phase, sha, items):
    key = {"phase": phase, "sha": sha, "conflict": items.get("conflict"),
           "ci": sorted(c["name"] or "" for c in items.get("ci_failed", [])),
           "review": sorted(f'{r["id"]}:{r.get("last_comment_id", "")}' for r in items.get("review", []))}
    return hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:12]


def classify(snap, state, now=None):
    now = now or datetime.now(timezone.utc)
    st = {**default_state(), **(state or {})}
    pr, viewer = snap["pr"], snap["viewer"]
    sha = pr["headRefOid"]
    out = {"pr": pr["number"], "url": pr["url"], "base": pr["baseRefName"], "head": pr["headRefName"],
           "head_sha": sha, "round": st["round"], "max_rounds": st["max_rounds"], "waiting_on": [],
           "previous_phase": st.get("last_phase"),
           "items": {"conflict": None, "behind_by": pr.get("behind_by"), "ci_failed": [], "review": []}}

    def done(phase):
        out["phase"] = phase
        out["fingerprint"] = fingerprint(phase, sha, out["items"])
        out["changed"] = phase != "WAITING" and out["fingerprint"] != st.get("last_reported")
        return out

    if pr["state"] in ("MERGED", "CLOSED"):
        out["waiting_on"] = [pr["state"].lower()]
        return done("DONE")

    failed, pending = checks(pr)
    reviews, awaiting_humans = review_items(pr, viewer, st)
    out["items"]["ci_failed"], out["items"]["review"] = failed, reviews
    if pr["mergeable"] == "CONFLICTING" or pr["mergeStateStatus"] == "DIRTY":
        out["items"]["conflict"] = "CONFLICTING"
    elif pr["mergeStateStatus"] == "BEHIND" or (pr.get("behind_by") or 0) > 0:
        # Base moved (e.g. another PR merged). Even with no textual conflict, CI ran against the old base.
        out["items"]["conflict"] = "BEHIND"

    # Highest priority first; payload always carries every item so one fixer round handles all of it.
    if out["items"]["conflict"] == "CONFLICTING":
        return done("CONFLICT")
    if failed:
        return done("CI_FAILED")
    if reviews:
        return done("REVIEW_ACTION")

    waits = []
    if pending:
        waits.append("checks: " + ", ".join(pending))
    if pr["mergeable"] == "UNKNOWN" or pr["mergeStateStatus"] == "UNKNOWN":
        waits.append("GitHub computing mergeability")
    for rr in pr["reviewRequests"]["nodes"]:
        rv = rr.get("requestedReviewer")
        if rv and is_bot(rv):
            waits.append(f"bot review from {login(rv)}")
    pushed = parse_ts(st.get("last_push_at"))
    if pushed and (now - pushed).total_seconds() < st["settle_minutes"] * 60:
        waits.append(f"settle window ({st['settle_minutes']} min after last push) for review bots")
    if waits:
        out["waiting_on"] = waits
        return done("WAITING")
    # Only update once CI is quiet, so a busy base branch can't keep cancelling runs.
    if out["items"]["conflict"] == "BEHIND":
        return done("BEHIND")

    # CI green is not enough: a bot that reviewed an older commit (e.g. before update-branch merged
    # the base in) has not reviewed what would be merged. Ask it again (SKILL.md, STALE_REVIEW).
    stale = stale_bot_reviews(pr, st)
    if stale:
        out["waiting_on"] = stale
        return done("STALE_REVIEW")

    blockers = list(awaiting_humans)
    for rr in pr["reviewRequests"]["nodes"]:
        rv = rr.get("requestedReviewer") or {}
        if not is_bot(rv):
            blockers.append(f"review from {rv.get('login') or rv.get('slug') or rv.get('name')}")
    if pr.get("isDraft"):
        blockers.append("PR is a draft (mark ready for review)")
    if pr["mergeStateStatus"] not in ("CLEAN", "HAS_HOOKS", "UNSTABLE"):
        if pr.get("reviewDecision") == "CHANGES_REQUESTED":
            blockers.append("a reviewer's 'changes requested' (re-request their review)")
        elif pr.get("reviewDecision") == "REVIEW_REQUIRED":
            blockers.append("required approving review")
        if not blockers:
            blockers.append(f"branch protection (mergeStateStatus={pr['mergeStateStatus']})")
        out["waiting_on"] = blockers
        return done("BLOCKED_ON_HUMAN")
    if pr.get("isDraft"):
        out["waiting_on"] = blockers
        return done("BLOCKED_ON_HUMAN")
    out["waiting_on"] = blockers  # informational: human threads still open but merge isn't blocked
    return done("READY")


def main():
    snap_src, state_path = sys.argv[1], sys.argv[2]
    snap = json.load(sys.stdin if snap_src == "-" else open(snap_src))
    try:
        state = json.load(open(state_path))
    except FileNotFoundError:
        state = default_state()
    print(json.dumps(classify(snap, state), indent=2))


if __name__ == "__main__":
    main()
