"""Tests for the deterministic Curator, IdentityResolver, and parsers."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from pks.config import PKSConfig
from pks.curator.identity import IdentityResolver, normalize_identifier
from pks.curator.pipeline import CuratorPipeline
from pks.models import Person
from pks.storage import CuratedArchiveDB

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_VAULT = REPO_ROOT / "examples" / "sample_vault"


class IdentityResolverTests(unittest.TestCase):
    def test_normalize_email_angle_brackets(self) -> None:
        self.assertEqual(normalize_identifier("Mike <Mike@Example.com>", "email"), "mike@example.com")

    def test_resolves_across_channels(self) -> None:
        resolver = IdentityResolver(
            [
                Person(
                    person_id="mike",
                    display_name="Mike",
                    identifiers={
                        "email": ["mike@example.com"],
                        "whatsapp": ["Mike", "+1-555-0100"],
                    },
                )
            ]
        )
        self.assertEqual(resolver.resolve("Mike <mike@example.com>", "email"), "mike")
        self.assertEqual(resolver.resolve("Mike", "whatsapp"), "mike")
        self.assertEqual(resolver.resolve("unknown@example.com", "email"), None)


class CuratorPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="pks-test-"))
        self.config = PKSConfig.load(
            settings_path=REPO_ROOT / "config" / "settings.example.yml",
            data_dir_override=self.tmp,
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_curate_sample_vault_and_idempotency(self) -> None:
        pipeline = CuratorPipeline(self.config)
        first = pipeline.run(source_dir=SAMPLE_VAULT)

        self.assertEqual(first.errors, [])
        self.assertEqual(first.files_scanned, 3)
        self.assertEqual(first.files_ingested, 3)
        # 1 email + 3 whatsapp messages + 1 markdown note = 5 records
        self.assertEqual(first.records_written, 5)

        archived_files = list(self.config.storage.raw_archive_dir.iterdir())
        self.assertEqual(len(archived_files), 3)

        # Running again on the exact same inputs must be a no-op (SHA-256 dedupe)
        second = pipeline.run(source_dir=SAMPLE_VAULT)
        self.assertEqual(second.files_ingested, 0)
        self.assertEqual(second.files_skipped_duplicate, 3)
        self.assertEqual(second.records_written, 0)

        with CuratedArchiveDB(self.config.storage.archive_db_path) as db:
            stats = db.get_summary_stats()
            self.assertEqual(stats["raw_sources"], 3)
            self.assertEqual(stats["records"], 5)
            self.assertEqual(db.count_records_for_person("mike", "email"), 1)
            self.assertEqual(db.count_records_for_person("mike", "whatsapp"), 2)
            self.assertEqual(db.count_records_for_person("self", "whatsapp"), 1)


if __name__ == "__main__":
    unittest.main()
