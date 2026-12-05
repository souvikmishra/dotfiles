"""Tests for classify.py. Run: python3 -m unittest discover -s ~/.claude/skills/pr-shepherd/tests"""
import copy
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import classify  # noqa: E402

NOW = datetime(2026, 11, 18, 12, 0, tzinfo=timezone.utc)
ME = "me"
MARK = classify.AGENT_MARKER


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def user(login):
    return {"login": login, "__typename": "User"}


def bot(login):
    return {"login": login, "__typename": "Bot"}


def check(name, status="COMPLETED", conclusion="SUCCESS", required=True):
    return {"__typename": "CheckRun", "name": name, "status": status, "conclusion": conclusion,
            "detailsUrl": f"https://ci/{name}", "isRequired": required,
            "checkSuite": {"workflowRun": {"databaseId": 99}}}


def thread(tid, comments, resolved=False, outdated=False, path="src/a.py", line=10):
    return {"id": tid, "isResolved": resolved, "isOutdated": outdated, "path": path, "line": line,
            "comments": {"nodes": [
                {"id": f"{tid}-c{i}", "databaseId": i, "author": a, "body": b,
                 "createdAt": iso(NOW - timedelta(minutes=30)), "url": f"https://gh/{tid}/{i}"}
                for i, (a, b) in enumerate(comments)]}}


def base_snapshot():
    return {
        "viewer": ME,
        "fetched_at": iso(NOW),
        "pr": {
            "number": 412, "url": "https://github.com/acme/shop/pull/412",
            "state": "OPEN", "isDraft": False,
            "mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN", "reviewDecision": "APPROVED",
            "headRefName": "feat/search", "baseRefName": "develop", "headRefOid": "abc123",
            "commits": {"nodes": [{"commit": {"oid": "abc123", "committedDate": iso(NOW - timedelta(hours=1)),
                                              "statusCheckRollup": {"state": "SUCCESS", "contexts": {"nodes": [
                                                  check("lint"), check("test")]}}}}]},
            "reviewRequests": {"nodes": []},
            "reviews": {"nodes": []},
            "reviewThreads": {"nodes": []},
            "comments": {"nodes": []},
        },
    }


def base_state(**kw):
    s = classify.default_state()
    s["last_push_at"] = iso(NOW - timedelta(hours=1))
    s.update(kw)
    return s


def run(snap, state=None):
    return classify.classify(snap, state or base_state(), now=NOW)


class Phases(unittest.TestCase):
    def test_clean_pr_is_ready(self):
        r = run(base_snapshot())
        self.assertEqual(r["phase"], "READY")
        self.assertTrue(r["changed"])

    def test_merged_is_done(self):
        s = base_snapshot(); s["pr"]["state"] = "MERGED"
        self.assertEqual(run(s)["phase"], "DONE")

    def test_closed_is_done(self):
        s = base_snapshot(); s["pr"]["state"] = "CLOSED"
        self.assertEqual(run(s)["phase"], "DONE")

    def test_pending_checks_wait(self):
        s = base_snapshot()
        s["pr"]["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"][1] = check("test", "IN_PROGRESS", None)
        s["pr"]["mergeStateStatus"] = "BLOCKED"
        self.assertEqual(run(s)["phase"], "WAITING")

    def test_failed_check_is_ci_failed_even_if_others_pending(self):
        s = base_snapshot()
        s["pr"]["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"] = [
            check("lint", conclusion="FAILURE"), check("test", "QUEUED", None)]
        r = run(s)
        self.assertEqual(r["phase"], "CI_FAILED")
        self.assertEqual([c["name"] for c in r["items"]["ci_failed"]], ["lint"])
        self.assertEqual(r["items"]["ci_failed"][0]["run_id"], 99)

    def test_legacy_status_context_failure(self):
        s = base_snapshot()
        s["pr"]["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"].append(
            {"__typename": "StatusContext", "context": "ci/jenkins", "state": "ERROR", "targetUrl": "u", "isRequired": True})
        self.assertEqual(run(s)["phase"], "CI_FAILED")

    def test_skipped_and_neutral_are_fine(self):
        s = base_snapshot()
        s["pr"]["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"] += [
            check("deploy", conclusion="SKIPPED"), check("info", conclusion="NEUTRAL")]
        self.assertEqual(run(s)["phase"], "READY")

    def test_conflict(self):
        s = base_snapshot(); s["pr"]["mergeable"] = "CONFLICTING"; s["pr"]["mergeStateStatus"] = "DIRTY"
        r = run(s)
        self.assertEqual(r["phase"], "CONFLICT")
        self.assertEqual(r["items"]["conflict"], "CONFLICTING")

    def test_behind_by_branch_protection(self):
        s = base_snapshot(); s["pr"]["mergeStateStatus"] = "BEHIND"
        r = run(s)
        self.assertEqual(r["phase"], "BEHIND")
        self.assertEqual(r["items"]["conflict"], "BEHIND")

    def test_behind_base_without_protection_is_not_ready(self):
        # Another PR merged into base: GitHub still says CLEAN, but CI ran against the old base.
        s = base_snapshot(); s["pr"]["behind_by"] = 3
        r = run(s)
        self.assertEqual(r["phase"], "BEHIND")
        self.assertEqual(r["items"]["conflict"], "BEHIND")
        self.assertEqual(r["items"]["behind_by"], 3)

    def test_behind_waits_for_running_ci_first(self):
        s = base_snapshot(); s["pr"]["behind_by"] = 2
        s["pr"]["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"][1] = check("test", "IN_PROGRESS", None)
        self.assertEqual(run(s)["phase"], "WAITING")

    def test_behind_is_folded_into_review_round(self):
        s = base_snapshot(); s["pr"]["behind_by"] = 1
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(bot("coderabbitai[bot]"), "x")])]
        r = run(s)
        self.assertEqual(r["phase"], "REVIEW_ACTION")
        self.assertEqual(r["items"]["conflict"], "BEHIND")  # fixer merges base in the same round

    def test_conflicting_beats_behind(self):
        s = base_snapshot(); s["pr"]["behind_by"] = 4; s["pr"]["mergeable"] = "CONFLICTING"
        r = run(s)
        self.assertEqual(r["phase"], "CONFLICT")
        self.assertEqual(r["items"]["conflict"], "CONFLICTING")

    def test_up_to_date_is_ready(self):
        s = base_snapshot(); s["pr"]["behind_by"] = 0
        self.assertEqual(run(s)["phase"], "READY")

    def test_previous_phase_exposed(self):
        r = run(base_snapshot(), base_state(last_phase="BEHIND"))
        self.assertEqual(r["previous_phase"], "BEHIND")

    def test_unknown_mergeability_waits(self):
        s = base_snapshot(); s["pr"]["mergeable"] = "UNKNOWN"; s["pr"]["mergeStateStatus"] = "UNKNOWN"
        self.assertEqual(run(s)["phase"], "WAITING")

    def test_conflict_payload_includes_other_items(self):
        s = base_snapshot(); s["pr"]["mergeable"] = "CONFLICTING"
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(bot("coderabbitai[bot]"), "rename this")])]
        r = run(s)
        self.assertEqual(r["phase"], "CONFLICT")
        self.assertEqual(len(r["items"]["review"]), 1)


class Reviews(unittest.TestCase):
    def test_unresolved_bot_thread_is_action(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(bot("coderabbitai[bot]"), "null check missing")])]
        r = run(s)
        self.assertEqual(r["phase"], "REVIEW_ACTION")
        item = r["items"]["review"][0]
        self.assertEqual(item["kind"], "thread")
        self.assertEqual(item["thread_id"], "T1")
        self.assertTrue(item["from_bot"])
        self.assertEqual(item["path"], "src/a.py")

    def test_bot_detected_by_login_suffix(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(user("something[bot]"), "x")])]
        self.assertTrue(run(s)["items"]["review"][0]["from_bot"])

    def test_resolved_thread_ignored(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(bot("coderabbitai[bot]"), "x")], resolved=True)]
        self.assertEqual(run(s)["phase"], "READY")

    def test_human_thread_answered_by_agent_waits_on_human(self):
        s = base_snapshot(); s["pr"]["mergeStateStatus"] = "BLOCKED"
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(user("alice"), "use a map"), (user(ME), MARK + " Fixed in abc123")])]
        r = run(s)
        self.assertEqual(r["phase"], "BLOCKED_ON_HUMAN")
        self.assertTrue(any("alice" in w for w in r["waiting_on"]))

    def test_human_reply_after_agent_reply_is_action_again(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(user("alice"), "use a map"), (user(ME), MARK + " Fixed"), (user("alice"), "still wrong")])]
        r = run(s)
        self.assertEqual(r["phase"], "REVIEW_ACTION")
        self.assertEqual(r["items"]["review"][0]["comments"][-1]["body"], "still wrong")

    def test_thread_marked_handled_at_last_comment_is_skipped_until_new_reply(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(user("alice"), "use a map"), (user(ME), MARK + " Fixed"), (user("alice"), "thanks!")])]
        st = base_state(handled=["T1:T1-c2"])
        self.assertEqual(run(s, st)["phase"], "READY")
        s["pr"]["reviewThreads"]["nodes"][0]["comments"]["nodes"].append(
            {"id": "T1-c3", "author": user("alice"), "body": "actually one more thing", "createdAt": iso(NOW), "url": "u"})
        self.assertEqual(run(s, st)["phase"], "REVIEW_ACTION")

    def test_users_own_unmarked_comment_is_action(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(user(ME), "agent, please also handle empty input")])]
        self.assertEqual(run(s)["phase"], "REVIEW_ACTION")

    def test_review_body_from_bot_unhandled_is_action_then_handled(self):
        s = base_snapshot()
        s["pr"]["reviews"]["nodes"] = [{"id": "R1", "author": bot("copilot-pull-request-reviewer"), "state": "COMMENTED",
                                       "body": "Consider adding tests", "submittedAt": iso(NOW), "url": "u"}]
        self.assertEqual(run(s)["phase"], "REVIEW_ACTION")
        self.assertEqual(run(s, base_state(handled=["R1"]))["phase"], "READY")

    def test_empty_review_body_ignored(self):
        s = base_snapshot()
        s["pr"]["reviews"]["nodes"] = [{"id": "R1", "author": user("alice"), "state": "APPROVED", "body": "", "submittedAt": iso(NOW), "url": "u"}]
        self.assertEqual(run(s)["phase"], "READY")

    def test_issue_comment_from_ignored_bot_skipped(self):
        s = base_snapshot()
        s["pr"]["comments"]["nodes"] = [{"id": "C1", "author": bot("vercel[bot]"), "body": "Preview ready", "createdAt": iso(NOW), "url": "u"}]
        self.assertEqual(run(s)["phase"], "READY")

    def test_issue_comment_from_human_is_action(self):
        s = base_snapshot()
        s["pr"]["comments"]["nodes"] = [{"id": "C1", "author": user("bob"), "body": "Can we split this?", "createdAt": iso(NOW), "url": "u"}]
        r = run(s)
        self.assertEqual(r["phase"], "REVIEW_ACTION")
        self.assertFalse(r["items"]["review"][0]["from_bot"])

    def test_bot_trigger_commands_ignored(self):
        s = base_snapshot()
        s["pr"]["comments"]["nodes"] = [
            {"id": "C1", "author": user(ME), "body": "@greptile-apps", "createdAt": iso(NOW), "url": "u"},
            {"id": "C2", "author": user(ME), "body": "@coderabbitai review", "createdAt": iso(NOW), "url": "u"},
            {"id": "C3", "author": user(ME), "body": "/gemini review", "createdAt": iso(NOW), "url": "u"}]
        self.assertEqual(run(s)["phase"], "READY")

    def test_agents_own_issue_comment_ignored(self):
        s = base_snapshot()
        s["pr"]["comments"]["nodes"] = [{"id": "C1", "author": user(ME), "body": MARK + " Addressed review", "createdAt": iso(NOW), "url": "u"}]
        self.assertEqual(run(s)["phase"], "READY")


class Waiting(unittest.TestCase):
    def test_settle_window_after_push(self):
        st = base_state(last_push_at=iso(NOW - timedelta(minutes=3)))
        r = run(base_snapshot(), st)
        self.assertEqual(r["phase"], "WAITING")
        self.assertTrue(any("settle" in w for w in r["waiting_on"]))

    def test_pending_bot_review_request_waits(self):
        s = base_snapshot()
        s["pr"]["reviewRequests"]["nodes"] = [{"requestedReviewer": bot("copilot-pull-request-reviewer")}]
        self.assertEqual(run(s)["phase"], "WAITING")

    def test_pending_human_review_request_does_not_wait(self):
        s = base_snapshot(); s["pr"]["mergeStateStatus"] = "BLOCKED"; s["pr"]["reviewDecision"] = "REVIEW_REQUIRED"
        s["pr"]["reviewRequests"]["nodes"] = [{"requestedReviewer": user("alice")}]
        r = run(s)
        self.assertEqual(r["phase"], "BLOCKED_ON_HUMAN")
        self.assertTrue(any("alice" in w for w in r["waiting_on"]))

    def test_draft_is_blocked_on_human(self):
        s = base_snapshot(); s["pr"]["isDraft"] = True; s["pr"]["mergeStateStatus"] = "DRAFT"
        r = run(s)
        self.assertEqual(r["phase"], "BLOCKED_ON_HUMAN")
        self.assertTrue(any("draft" in w for w in r["waiting_on"]))


class ChangeDetection(unittest.TestCase):
    def test_same_fingerprint_not_changed(self):
        s = base_snapshot()
        fp = run(s)["fingerprint"]
        self.assertFalse(run(s, base_state(last_reported=fp))["changed"])

    def test_new_comment_changes_fingerprint(self):
        s = base_snapshot()
        s["pr"]["reviewThreads"]["nodes"] = [thread("T1", [(bot("coderabbitai[bot]"), "x")])]
        fp = run(s)["fingerprint"]
        s2 = copy.deepcopy(s)
        s2["pr"]["reviewThreads"]["nodes"].append(thread("T2", [(user("alice"), "y")]))
        self.assertTrue(run(s2, base_state(last_reported=fp))["changed"])

    def test_new_head_sha_changes_fingerprint(self):
        s = base_snapshot()
        fp = run(s)["fingerprint"]
        s["pr"]["headRefOid"] = "def456"
        self.assertTrue(run(s, base_state(last_reported=fp))["changed"])

    def test_waiting_never_changed(self):
        st = base_state(last_push_at=iso(NOW - timedelta(minutes=1)))
        self.assertFalse(run(base_snapshot(), st)["changed"])


if __name__ == "__main__":
    unittest.main()


OLD = "1" * 40
HEAD = "2" * 40


def on_head(snap):
    snap["pr"]["headRefOid"] = HEAD
    snap["pr"]["commits"]["nodes"][0]["commit"]["oid"] = HEAD
    return snap


def bot_review(rid, login, oid, minutes_ago=20):
    return {"id": rid, "state": "COMMENTED", "body": "No new issues found.", "url": f"https://gh/{rid}",
            "submittedAt": iso(NOW - timedelta(minutes=minutes_ago)), "author": bot(login),
            "commit": {"oid": oid}}


def bot_summary(cid, login, oid):
    # Greptile-style summary comment, edited in place, naming the commit it last reviewed.
    return {"id": cid, "url": f"https://gh/{cid}", "author": bot(login),
            "createdAt": iso(NOW - timedelta(minutes=40)), "updatedAt": iso(NOW - timedelta(minutes=20)),
            "body": f"Confidence 5/5. Last reviewed commit: [x](https://github.com/acme/shop/commit/{oid})"}


class StaleBotReviews(unittest.TestCase):
    """READY needs every review bot's latest review to cover the current head, not an older commit
    (e.g. after update-branch merged the base in, bots often don't re-run on their own)."""

    def handled(self, *ids):
        return base_state(handled=list(ids))

    def test_bot_review_of_an_older_commit_is_not_ready(self):
        s = on_head(base_snapshot())
        s["pr"]["reviews"]["nodes"] = [bot_review("R1", "example-reviewer", OLD)]
        r = run(s, self.handled("R1"))
        self.assertEqual(r["phase"], "STALE_REVIEW")
        self.assertTrue(any("example-reviewer" in w and OLD[:8] in w for w in r["waiting_on"]))

    def test_bot_summary_comment_of_an_older_commit_is_not_ready(self):
        s = on_head(base_snapshot())
        s["pr"]["comments"]["nodes"] = [bot_summary("C1", "greptile-apps", OLD)]
        r = run(s, self.handled("C1"))
        self.assertEqual(r["phase"], "STALE_REVIEW")
        self.assertTrue(any("greptile-apps" in w for w in r["waiting_on"]))

    def test_bots_that_reviewed_the_head_are_ready(self):
        s = on_head(base_snapshot())
        s["pr"]["reviews"]["nodes"] = [bot_review("R0", "example-reviewer", OLD, 60), bot_review("R1", "example-reviewer", HEAD)]
        s["pr"]["comments"]["nodes"] = [bot_summary("C1", "greptile-apps", HEAD)]
        self.assertEqual(run(s, self.handled("R0", "R1", "C1"))["phase"], "READY")

    def test_one_stale_bot_is_enough_to_block(self):
        s = on_head(base_snapshot())
        s["pr"]["reviews"]["nodes"] = [bot_review("R1", "example-reviewer", HEAD)]
        s["pr"]["comments"]["nodes"] = [bot_summary("C1", "greptile-apps", OLD)]
        r = run(s, self.handled("R1", "C1"))
        self.assertEqual(r["phase"], "STALE_REVIEW")
        self.assertFalse(any("example-reviewer" in w for w in r["waiting_on"]))

    def test_settle_window_still_waits_first(self):
        s = on_head(base_snapshot())
        s["pr"]["reviews"]["nodes"] = [bot_review("R1", "example-reviewer", OLD)]
        st = self.handled("R1"); st["last_push_at"] = iso(NOW - timedelta(minutes=2))
        self.assertEqual(run(s, st)["phase"], "WAITING")

    def test_ignored_bots_and_humans_do_not_count(self):
        s = on_head(base_snapshot())
        s["pr"]["comments"]["nodes"] = [bot_summary("C1", "vercel", OLD)]
        rv = bot_review("R1", "alice", OLD); rv["author"] = user("alice"); rv["state"] = "APPROVED"
        s["pr"]["reviews"]["nodes"] = [rv]
        self.assertEqual(run(s, self.handled("C1", "R1"))["phase"], "READY")

    def test_stale_review_fingerprint_is_stable_until_the_head_moves(self):
        s = on_head(base_snapshot())
        s["pr"]["reviews"]["nodes"] = [bot_review("R1", "example-reviewer", OLD)]
        st = self.handled("R1")
        first = run(s, st)
        st["last_reported"] = first["fingerprint"]
        self.assertFalse(run(s, st)["changed"])
