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

    def test_independent_thresholds_and_recursion_guard(self):
        stop = lambda n, **kw: self.hook('stop', last_assistant_message='😀' * n, **kw)
        self.assertFalse(stop(1999))
        self.assertFalse(stop(1, session='b'))
        self.assertFalse(stop(1, stop_hook_active=True))
        self.assertIn('rsi_execution_create', stop(1)['reason'])
        self.assertFalse(stop(1))
        self.assertIn('rsi_execution_create', stop(1999)['reason'])
        self.hook('post-tool-use', tool_name='mcp__cosens__memory_write')
        self.assertFalse(stop(1000))
        self.hook('post-tool-use', tool_name='mcp__cosens__memory_write')
        self.assertIn('rsi_execution_create', stop(1000)['reason'])
        reason = stop(9000)['reason']
        self.assertIn('rsi_execution_create', reason)
        self.assertIn('memory_write', reason)
        self.assertNotIn('😀', next(Path(self.data).glob('*.json')).read_text())

    def test_memory_and_learning_coincide_only_on_fifth_stop(self):
        for i in range(5):
            out = self.hook('stop', last_assistant_message='字' * 2000)
            self.assertEqual(out['decision'], 'block')
            self.assertIn('rsi_execution_create', out['reason'])
            self.assertEqual('memory_write' in out['reason'], i == 4)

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
