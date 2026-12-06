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


class Gate(unittest.TestCase):
    def blocks(self, entries, active=False):
        return gate.decide({"stop_hook_active": active}, entries) is not None

    def test_ui_edit_without_check_blocks(self):
        t = [user("add a button"), use("Write", file_path="/app/src/components/Button.tsx"), tool_result()]
        out = gate.decide({}, t)
        self.assertEqual(out["decision"], "block")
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
        r = run(json.dumps({"transcript_path": f.name, "stop_hook_active": False}))
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        r = run("garbage")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
