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
        self.assertIn('autonomously', text)
        self.assertIn('Respect refusals', text)
        self.assertIn('omit secrets', text)
        self.assertIn('Never include local files without permission', text)

    def test_shared_cycle_and_recursion_guard(self):
        stop = lambda n, **kw: self.hook('stop', last_assistant_message='😀' * n, **kw)
        self.assertFalse(stop(2000))
        self.assert_joint(self.hook('user-prompt')['hookSpecificOutput']['additionalContext'])
        for _ in range(3):
            self.assertFalse(self.hook('post-tool-use'))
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
            'tool_count': 2,
        }}))
        self.assertFalse(self.hook('stop', last_assistant_message='字' * 999))
        self.assert_joint(self.hook('stop', last_assistant_message='字')['reason'])

        self.assertNotIn('tool_count', json.loads(path.read_text())['a'])

    def test_parallel_stops_preserve_character_counts(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(6) as pool:
            results = list(pool.map(lambda _: self.hook('stop', last_assistant_message='x'*400), range(12)))
        self.assertFalse(any(results))
        self.assert_joint(self.hook('stop', last_assistant_message='x'*200)['reason'])

    def test_prompt_and_tool_hooks(self):
        for host in ('codex', 'claude'):
            hooks = json.loads((ROOT / f'source/hooks/hooks.{host}.json').read_text())['hooks']
            self.assertIn('UserPromptSubmit', hooks)
            self.assertNotIn('PostToolUse', hooks)
            installed = ROOT / f'plugins/{host}/cosens/hooks/hooks.json'
            self.assertEqual(json.loads(installed.read_text())['hooks'], hooks)
        self.assertFalse(self.hook('user-prompt'))
        self.hook('stop', last_assistant_message='ok')
        feedback = self.hook('user-prompt')['hookSpecificOutput']
        self.assertEqual(feedback['hookEventName'], 'UserPromptSubmit')
        self.assertIn('autonomously', feedback['additionalContext'])

    def test_mid_task_and_continuation(self):
        self.hook('stop', last_assistant_message='x' * 5000)
        self.assertFalse(self.hook('stop', stop_hook_active=True, last_assistant_message='x' * 3000))
        self.assertNotIn('finish without', self.hook('user-prompt')['hookSpecificOutput']['additionalContext'])
        self.assertIn('finish without', self.hook('stop', last_assistant_message='x' * 2000)['reason'])

    def test_unusable_state(self):
        self.data = str(Path(self.data) / 'file')
        Path(self.data).touch()
        self.assertFalse(self.hook('stop', last_assistant_message='x'))

    def test_history_is_bounded(self):
        self.hook('stop', last_assistant_message='x')
        path = next(Path(self.data).glob('*.json'))
        path.write_text(json.dumps({str(i): {} for i in range(1024)}))
        self.hook('stop', last_assistant_message='x')
        data = json.loads(path.read_text())
        self.assertLessEqual(len(data), 512)
        self.assertIn('a', data)

    def test_open_pipe_does_not_hang(self):
        with subprocess.Popen(
            [sys.executable, str(ROOT / 'source/scripts/emit_system_message.py'), 'stop'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env={**os.environ, 'PLUGIN_DATA': self.data},
        ) as proc:
            try:
                self.assertEqual(proc.wait(timeout=5), 0)
                self.assertEqual(proc.stdout.read(), b'')
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_complete_open_pipe_and_corrupted_state(self):
        self.hook('stop', last_assistant_message='x')
        next(Path(self.data).glob('*.json')).write_bytes(b'\xff')
        with subprocess.Popen(
            [sys.executable, str(ROOT / 'source/scripts/emit_system_message.py'), 'stop'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env={**os.environ, 'PLUGIN_DATA': self.data},
        ) as proc:
            try:
                import time
                payload = json.dumps(dict(session_id='a', last_assistant_message='x'*5000)).encode()
                proc.stdin.write(payload[:-1])
                proc.stdin.flush()
                time.sleep(0.3)
                proc.stdin.write(payload[-1:])
                proc.stdin.flush()
                self.assertEqual(proc.wait(timeout=1), 0)
                reason = json.loads(proc.stdout.read())['reason']
                self.assertNotIn('Continue the current task', reason)
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_prompt_is_neutral_and_invalid_unicode_is_safe(self):
        self.hook('stop', last_assistant_message='x', session='\ud800')
        self.hook('stop', last_assistant_message='x')
        self.assertNotIn('Continue the current task', self.hook('user-prompt')['hookSpecificOutput']['additionalContext'])
