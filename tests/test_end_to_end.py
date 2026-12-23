"""End-to-end tests for Synthesizer, frontmatter lint, and Companion retrieval."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from pks.companion import Companion
from pks.config import PKSConfig
from pks.curator import CuratorPipeline
from pks.synthesizer import Synthesizer

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_VAULT = REPO_ROOT / "examples" / "sample_vault"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import lint_frontmatter  # noqa: E402


class EndToEndFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="pks-e2e-"))
        self.config = PKSConfig.load(
            settings_path=REPO_ROOT / "config" / "settings.example.yml",
            data_dir_override=self.tmp,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_curate_synthesize_lint_and_ask(self) -> None:
        CuratorPipeline(self.config).run(source_dir=SAMPLE_VAULT)

        written = Synthesizer(self.config).run(limit=50, append_log=False)
        self.assertEqual(len(written), 1)
        note_path = written[0]
        self.assertTrue(note_path.exists())

        errors = lint_frontmatter.lint_file(note_path, check_id_matches_filename=True)
        self.assertEqual(errors, [], f"Unexpected frontmatter errors: {errors}")

        companion = Companion(self.config)
        exact = companion.answer("How many messages do I have?")
        self.assertIn("5 total record(s)", exact)
        self.assertIn("Curated Archive", exact)

        search_reply = companion.answer("inverter")
        self.assertIn("summary-batch-", search_reply)
        self.assertIn("Knowledge Base", search_reply)

        mike = companion.count_person_messages("mike")
        self.assertEqual(mike["count"], 3)
        self.assertGreaterEqual(len(mike["channels"]), 2)


if __name__ == "__main__":
    unittest.main()
