import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui-check-gate.py")
spec = importlib.util.spec_from_file_location("gate", HOOK)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def user(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def tool_result():
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}


def meta(text):
    return {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": text}]}}


def use(name, **inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def at(entry, ts):
    return {**entry, "timestamp": ts}


class Gate(unittest.TestCase):
    def blocks(self, entries, active=False, sub=(), cwd="/app"):
        return gate.decide({"stop_hook_active": active, "cwd": cwd}, entries, sub) is not None

    def test_ui_edit_without_check_blocks(self):
        t = [user("add a button"), use("Write", file_path="/app/src/components/Button.tsx"), tool_result()]
        out = gate.decide({"cwd": "/app"}, t)
        self.assertEqual(out["decision"], "block")
        self.assertTrue(out["reason"].startswith("Reminder, not a failure"))
        self.assertIn("Button.tsx", out["reason"])

    def test_ui_edit_with_check_passes(self):
        t = [user("add a button"), use("Edit", file_path="/app/src/Button.tsx"), tool_result(),
             use("Skill", skill="baseline-ui"), meta("skill body"), tool_result()]
        self.assertFalse(self.blocks(t))

    def test_namespaced_skill_counts(self):
        t = [user("x"), use("Edit", file_path="/app/a.css"), use("Skill", skill="ibelick:fixing-accessibility")]
        self.assertFalse(self.blocks(t))

    def test_typed_slash_command_counts(self):
        t = [user("<command-name>/baseline-ui</command-name>"), use("Edit", file_path="/app/page.tsx")]
        self.assertFalse(self.blocks(t))

    def test_non_ui_and_test_files_pass(self):
        t = [user("x"), use("Edit", file_path="/app/README.md"), use("Write", file_path="/app/src/a.test.tsx"),
             use("Edit", file_path="/app/e2e/flow.tsx"), use("Write", file_path="/app/docs/mock.html"),
             use("Edit", file_path="/app/node_modules/x/y.css")]
        self.assertFalse(self.blocks(t))

    def test_files_outside_the_project_pass(self):
        # Real false positives from 7 Dec: a /tmp brief and a ~/.claude/plans page.
        t = [user("x"), use("Write", file_path="/tmp/corpus-v2-brief-section.html"),
             use("Edit", file_path="/Users/me/.claude/plans/handover.html"),
             use("Edit", file_path="/other-repo/src/page.tsx")]
        self.assertFalse(self.blocks(t))

    def test_non_product_folders_pass(self):
        # Real false positive from 7 Dec: a screenshot review board under outputs/.
        for p in ["/app/outputs/schema/evidence/p3-screens/index.html", "/app/design/reviews/round-4.html",
                  "/app/docs/design/mock.html", "/app/evidence/a.html", "/app/src/Button.stories.tsx"]:
            self.assertFalse(self.blocks([user("x"), use("Write", file_path=p)]), p)
        # A nested folder that happens to be called "design" inside the product still counts.
        self.assertTrue(self.blocks([user("x"), use("Edit", file_path="/app/src/components/design/Card.tsx")]))

    def test_cwd_in_a_subfolder_uses_the_repo_root(self):
        # Real miss from 7 Dec: Claude had cd'd into outputs/…, so product files looked "outside".
        repo = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", repo], check=True)
        sub = os.path.join(repo, "outputs", "playground")
        os.makedirs(sub)
        product = os.path.join(repo, "apps", "web", "src", "schema-filters.tsx")
        board = os.path.join(sub, "index.html")
        self.assertTrue(gate.decide({"cwd": sub}, [user("x"), use("Edit", file_path=product)]))
        self.assertIsNone(gate.decide({"cwd": sub}, [user("x"), use("Write", file_path=board)]))
        import shutil; shutil.rmtree(repo)

    def test_nested_repo_cwd_still_sees_the_launch_project(self):
        # Real miss from 7 Dec: the session was launched in the worktree, then cd'd into
        # outputs/playground, which is its own git repo. Subagents edited the worktree's .tsx.
        repo = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", repo], check=True)
        nested = os.path.join(repo, "outputs", "playground")
        os.makedirs(nested)
        subprocess.run(["git", "init", "-q", nested], check=True)
        start = {**user("x"), "cwd": repo}
        product = os.path.join(repo, "apps", "web", "src", "schema-filters.tsx")
        board = os.path.join(nested, "evidence", "screens", "index.html")
        self.assertTrue(gate.decide({"cwd": nested}, [start, use("Edit", file_path=product)]))
        self.assertIsNone(gate.decide({"cwd": nested}, [start, use("Write", file_path=board)]))
        import shutil; shutil.rmtree(repo)

    def test_subagent_ui_edits_count(self):
        main = [at(user("build the schema screen"), "2026-12-07T10:00:00Z")]
        sub = [at(use("Edit", file_path="/app/src/schema-filters.tsx"), "2026-12-07T10:05:00Z")]
        self.assertTrue(self.blocks(main, sub=sub))
        # Subagent edits from an earlier turn don't count.
        old = [at(use("Edit", file_path="/app/src/old.tsx"), "2026-12-07T09:00:00Z")]
        self.assertFalse(self.blocks(main, sub=old))

    def test_subagent_check_counts(self):
        main = [at(user("go"), "2026-12-07T10:00:00Z")]
        sub = [at(use("Edit", file_path="/app/src/a.tsx"), "2026-12-07T10:05:00Z"),
               at(use("Skill", skill="baseline-ui"), "2026-12-07T10:06:00Z")]
        self.assertFalse(self.blocks(main, sub=sub))

    def test_stop_hook_active_passes(self):
        t = [user("x"), use("Edit", file_path="/app/page.tsx")]
        self.assertTrue(self.blocks(t))
        self.assertFalse(self.blocks(t, active=True))

    def test_only_current_turn_counts(self):
        # Check ran in an earlier turn; this turn edits UI again without one.
        t = [user("one"), use("Edit", file_path="/app/a.tsx"), use("Skill", skill="baseline-ui"),
             user("two"), use("Edit", file_path="/app/b.tsx")]
        self.assertTrue(self.blocks(t))
        # UI edit in an earlier turn only: this turn is clean.
        t2 = [user("one"), use("Edit", file_path="/app/a.tsx"), user("two"), use("Edit", file_path="/app/x.py")]
        self.assertFalse(self.blocks(t2))

    def test_tool_results_and_meta_do_not_start_a_turn(self):
        t = [user("go"), use("Edit", file_path="/app/a.tsx"), tool_result(), meta("injected"), use("Read", file_path="/a")]
        self.assertTrue(self.blocks(t))

    def test_end_to_end_via_stdin_and_bad_input(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            for e in [user("x"), use("Write", file_path="/app/Card.jsx")]:
                f.write(json.dumps(e) + "\n")
            f.write("not json\n")
        run = lambda payload: subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True)
        r = run(json.dumps({"transcript_path": f.name, "stop_hook_active": False, "cwd": "/app"}))
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        # Same turn, but a subagent ran the check: passes.
        subdir = os.path.join(f.name[: -len(".jsonl")], "subagents")
        os.makedirs(subdir)
        with open(os.path.join(subdir, "agent-1.jsonl"), "w") as s:
            s.write(json.dumps(use("Skill", skill="fixing-accessibility")) + "\n")
        r = run(json.dumps({"transcript_path": f.name, "cwd": "/app"}))
        self.assertEqual(r.stdout, "")
        import shutil; shutil.rmtree(f.name[: -len(".jsonl")])
        r = run("garbage")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
