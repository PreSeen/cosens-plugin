import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Reminders(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = folder.name

    def hook(self, event, session='a', **fields):
        proc = subprocess.run(
            [sys.executable, str(ROOT / 'source/scripts/emit_system_message.py'), event],
            env={**os.environ, 'PLUGIN_DATA': self.data},
            input=json.dumps(dict(session_id=session, **fields)), text=True,
            check=True, capture_output=True)
        return json.loads(proc.stdout) if proc.stdout else {}

    def assert_joint(self, text):
        self.assertIn('memory_write', text)
        self.assertIn('rsi_execution_create', text)
        self.assertIn('explicit', text)

    def test_shared_cycle_and_recursion_guard(self):
        stop = lambda n, **kw: self.hook('stop', last_assistant_message='😀' * n, **kw)
        self.assertFalse(stop(2000))
        self.assert_joint(self.hook('user-prompt')['hookSpecificOutput']['additionalContext'])
        for name in ('memory_write', 'rsi_execution_create', 'Read'):
            result = self.hook('post-tool-use', tool_name='mcp__cosens__' + name)
        self.assert_joint(result['hookSpecificOutput']['additionalContext'])
        self.assertFalse(stop(2999))
        self.assertFalse(stop(1, session='b'))
        self.assertFalse(stop(1, stop_hook_active=True))
        result = stop(1)
        self.assertEqual(result['decision'], 'block')
        self.assert_joint(result['reason'])
        self.assertFalse(stop(4999))
        self.assert_joint(stop(1)['reason'])
        self.assertNotIn('😀', next(Path(self.data).glob('*.json')).read_text())

    def test_upgrade_counts_previous_output_only_once(self):
        self.hook('stop', last_assistant_message='a')
        path = next(Path(self.data).glob('*.json'))
        path.write_text(json.dumps({'a': {
            'accumulated_chars_since_last_memory_reminder': 4000,
            'assistant_chars_since_learning_reminder': 1000,
        }}))
        self.assertFalse(self.hook('stop', last_assistant_message='字' * 999))
        self.assert_joint(self.hook('stop', last_assistant_message='字')['reason'])

    def test_parallel_results_do_not_lose_counts(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(6) as pool:
            results = list(pool.map(lambda _: self.hook('post-tool-use', tool_name='Read'), range(12)))
        self.assertEqual(sum(map(bool, results)), 4)

    def test_prompt_and_tool_hooks(self):
        for host in ('codex', 'claude'):
            hooks = json.loads((ROOT / f'source/hooks/hooks.{host}.json').read_text())['hooks']
            self.assertIn('UserPromptSubmit', hooks)
            self.assertIn('PostToolUse', hooks)
        self.assertFalse(self.hook('user-prompt'))
        self.hook('stop', last_assistant_message='ok')
        feedback = self.hook('user-prompt')['hookSpecificOutput']
        self.assertEqual(feedback['hookEventName'], 'UserPromptSubmit')
        self.assertIn('explicit', feedback['additionalContext'])
        for n in range(1, 7):
            out = self.hook('post-tool-use', tool_name='Read')
            self.assertEqual(bool(out), n % 3 == 0)
