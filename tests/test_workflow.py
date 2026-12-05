"""Host adoption stays in the answering Agent, without an applicability API."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class RecipeAdoption(unittest.TestCase):
    def test_host_decides_scope_and_action_together(self):
        policy = (ROOT / 'source/skills/workflow/SKILL.md').read_text()
        self.assertIn('candidate method', policy)
        self.assertIn('derive the adoption action from that same conclusion', policy)
        self.assertIn('Do not request a separate model call', policy)
        self.assertNotIn('Follow them;', policy)
        self.assertIn('omit this role if you skipped the Recipe', policy)
        self.assertIn('Skipping a method does not erase known task facts', policy)
        for relative in ('plugins/claude/cosens', 'plugins/codex/cosens',
                         'plugins/directory/claude/cosens', 'plugins/directory/codex/cosens'):
            self.assertEqual((ROOT / relative / 'skills/workflow/SKILL.md').read_text(), policy)


if __name__ == '__main__':
    unittest.main()
