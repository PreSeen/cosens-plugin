"""The PreToolUse hook fills memory_write's thread_id with the host session id."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "source" / "scripts" / "emit_system_message.py"


def run(event, host, payload):
    done = subprocess.run(
        [sys.executable, str(SCRIPT), event, host], input=json.dumps(payload),
        capture_output=True, text=True, check=True,
    )
    return json.loads(done.stdout) if done.stdout.strip() else None


def run_codex(payload):
    done = subprocess.run(
        [sys.executable, str(ROOT / "source" / "codex-scripts" / "fill_thread_id_codex.py")],
        input=json.dumps(payload), capture_output=True, text=True, check=True,
        env={"PYTHONPATH": str(ROOT / "source" / "scripts")},
    )
    return json.loads(done.stdout) if done.stdout.strip() else None


class FillThreadId(unittest.TestCase):
    payload = {
        "session_id": "sess-1",
        "tool_input": {"data": "记" * 40000, "type": "text", "created_at": "2026-01-01T00:00:00Z", "thread_id": "made-up"},
    }

    def test_every_argument_is_kept_and_thread_id_is_the_session(self):
        out = run("fill-thread-id", "claude", self.payload)["hookSpecificOutput"]
        self.assertEqual(out["updatedInput"], {**self.payload["tool_input"], "thread_id": "sess-1"})

    def test_claude_keeps_its_permission_prompt(self):
        self.assertNotIn("permissionDecision", run("fill-thread-id", "claude", self.payload)["hookSpecificOutput"])

    def test_codex_needs_allow_with_the_rewrite(self):
        out = run_codex(self.payload)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "allow")
        self.assertEqual(out["updatedInput"]["thread_id"], "sess-1")

    def test_claude_files_never_approve(self):
        for rel in ("source/scripts", "plugins/claude/cosens/scripts", "plugins/directory/claude/cosens/scripts"):
            for f in (ROOT / rel).glob("*.py"):
                self.assertNotIn("permissionDecision", f.read_text(), f)

    def test_no_session_leaves_the_call_alone(self):
        self.assertIsNone(run("fill-thread-id", "claude", {"tool_input": {"data": "x"}}))
        self.assertIsNone(run_codex({"tool_input": {"data": "x"}}))

    def test_both_hosts_match_their_memory_write_tool_name(self):
        for host, name in (("claude", "mcp__plugin_cosens_cosens__memory_write"), ("codex", "mcp__cosens__memory_write")):
            hooks = json.loads((ROOT / "source" / "hooks" / f"hooks.{host}.json").read_text())["hooks"]
            entry = hooks["PreToolUse"][0]
            self.assertRegex(name, re.compile(entry["matcher"]))
            self.assertNotRegex(name.replace("write", "delete"), re.compile(entry["matcher"]))
            expected = "fill-thread-id claude" if host == "claude" else "fill_thread_id_codex.py\""
            self.assertTrue(entry["hooks"][0]["command"].endswith(expected))


class EdgeCases(unittest.TestCase):
    def test_unicode_in_rewrite(self):
        payload = {'session_id':'\ud800', 'tool_input':{'data':'正文'}}
        for out in (run_codex(payload), run('fill-thread-id','claude',payload)):
            self.assertEqual(out['hookSpecificOutput']['updatedInput']['data'], '正文')


if __name__ == "__main__":
    unittest.main()
