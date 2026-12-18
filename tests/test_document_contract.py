"""The plugin must describe the Gateway file-id upload contract."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

class DocumentContract(unittest.TestCase):
    def test_gateway_upload_flow_and_supported_rsi_tools(self):
        doc = (ROOT / 'source/skills/document/SKILL.md').read_text()
        guide = (ROOT / 'source/scripts/emit_system_message.py').read_text()
        workflow = (ROOT / 'source/skills/workflow/SKILL.md').read_text()
        for text in (doc, guide):
            self.assertIn('upload_file', text)
            self.assertIn('file_ids', text)
            self.assertNotIn('`document_upload` with metadata only', text)
            self.assertNotIn('`upload_url` that `document_upload` returns', text)
        for tool in ('rsi_rubrics_list', 'rsi_rubrics_get', 'rsi_recipe_test'):
            self.assertNotIn(tool, workflow)
