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


if __name__ == '__main__':
    unittest.main()
