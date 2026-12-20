"""The Chinese-platform packages: Friday brand, the CN MCP, skills only, no CoSens wording."""
import json
import struct
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CN = ROOT / 'plugins/cn'
URL = 'https://friday-rsi-cn.stardust-ai.com/mcp'


def text_files(base):
    return [p for p in base.rglob('*') if p.is_file() and p.suffix in ('.md', '.json')]


class CnPackages(unittest.TestCase):
    def test_no_cosens_wording_or_us_urls(self):
        for base in (CN, ROOT / '.codebuddy-plugin'):
            for path in text_files(base):
                body = path.read_text().lower()
                self.assertNotIn('cosens', body, path)
                self.assertNotIn('rsi.cosens.ai', body, path)

    def test_no_hooks(self):
        self.assertEqual([], [p for p in CN.rglob('*') if 'hooks' in p.name.lower()])

    def test_mcp_points_to_cn(self):
        workbuddy = json.loads((CN / 'workbuddy/friday/.mcp.json').read_text())
        doubao = json.loads((CN / 'doubao/friday/mcp.json').read_text())
        qwen = json.loads((CN / 'qwenwork/friday/connector/.mcp.json').read_text())
        for config in (workbuddy, doubao, qwen):
            self.assertEqual(['friday'], list(config['mcpServers']))
            self.assertEqual(URL, config['mcpServers']['friday']['url'])
        self.assertEqual('streamable-http', doubao['mcpServers']['friday']['type'])
        self.assertEqual('oauth', qwen['mcpServers']['friday']['auth_type'])
        self.assertNotIn('headers', json.dumps([workbuddy, doubao, qwen]))

    def test_doubao_display_keys_match_mcp_servers(self):
        plugin = json.loads((CN / 'doubao/friday/plugin.json').read_text())
        mcp = json.loads((CN / 'doubao/friday/mcp.json').read_text())
        shown = plugin['extensions']['com.doubao']['mcpServers']
        self.assertEqual(set(mcp['mcpServers']), set(shown))
        icon = CN / 'doubao/friday' / plugin['extensions']['com.doubao']['icon']
        data = icon.read_bytes()
        self.assertEqual((512, 512), struct.unpack('>II', data[16:24]))
        self.assertLess(len(data), 500 * 1024)

    def test_qwen_connector_and_skills(self):
        info = json.loads((CN / 'qwenwork/friday/connector/connector.json').read_text())
        self.assertEqual('friday', info['server_key'])
        self.assertRegex(info['server_key'], r'^[a-z0-9][a-z0-9_-]{1,127}$')
        for skill in (CN / 'qwenwork/friday/skills').iterdir():
            head = (skill / 'SKILL.md').read_text().split('---')[1]
            for key in ('name:', 'display_name:', 'author:', 'version:', 'initial_prompt:'):
                self.assertIn(key, head, skill)

    def test_skill_bodies_match_shared_source_apart_from_brand(self):
        for skill in (ROOT / 'source/skills').iterdir():
            source = (skill / 'SKILL.md').read_text()
            for host in ('workbuddy', 'doubao'):
                built = (CN / host / 'friday/skills' / skill.name / 'SKILL.md').read_text()
                self.assertEqual(source.replace('CoSens', 'Friday').replace('Cosens', 'Friday').replace('cosens', 'friday'), built)

    def test_workbuddy_catalog_lists_friday_only(self):
        catalog = json.loads((ROOT / '.codebuddy-plugin/marketplace.json').read_text())
        self.assertEqual(['friday'], [p['name'] for p in catalog['plugins']])
        self.assertTrue((ROOT / catalog['plugins'][0]['source'] / '.claude-plugin/plugin.json').exists())


if __name__ == '__main__':
    unittest.main()
