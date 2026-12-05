"""The skills and hook prompts name only parameters the Memory tools accept."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REMOVED = (
    "ingest_mode", "uploaded_at", "source_kind", "memory_scope", "wait_for_processing", "wait_timeout_seconds",
    "target_scope", "target_team_id", "source_description", "source_metadata", "provenance_metadata",
    "entity_type", "entity_attributes", "content_base64", "`type`", "`file`",
)


def guidance():
    for top in ("source", "plugins"):
        for path in sorted((ROOT / top).rglob("*")):
            if path.suffix in {".md", ".py", ".json"}:
                yield path.relative_to(ROOT), path.read_text(encoding="utf-8")


class WriteGuidance(unittest.TestCase):
    def test_no_removed_parameter_is_mentioned(self):
        found = [f"{path}: {name}" for path, text in guidance() for name in REMOVED
                 if re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", text)]
        self.assertEqual(found, [])

    def test_every_text_that_names_document_upload_stores_the_file_first(self):
        missing = [str(path) for path, text in guidance()
                   if path.suffix != ".json" and "document_upload" in text and "upload_file" not in text]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
