"""Deterministic Curator pipeline (Raw Vault -> Curated Archive)."""

from __future__ import annotations

import fnmatch
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from pks.config import PKSConfig
from pks.curator.identity import IdentityResolver
from pks.curator.parsers import parse_file
from pks.models import CurationStats, RawSource
from pks.storage import CuratedArchiveDB, ensure_buckets, sha256_file


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load_filters(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


class CuratorPipeline:
    """Scans source files, archives immutable copies, and writes normalized SQLite records."""

    def __init__(self, config: PKSConfig) -> None:
        self.config = config
        self.resolver = IdentityResolver.from_yaml(config.curator.identities_file)
        self.filters = _load_filters(config.curator.filters_file)

    def _is_path_excluded(self, path: Path) -> bool:
        include_exts = {ext.lower() for ext in self.filters.get("include_extensions", [])}
        if include_exts and path.suffix.lower() not in include_exts:
            return True
        for pattern in self.filters.get("exclude_paths", []) or []:
            if fnmatch.fnmatch(path.name, pattern):
                return True
        return False

    def _is_sender_excluded(self, sender_raw: str) -> bool:
        lowered = sender_raw.lower()
        for pattern in self.filters.get("exclude_senders", []) or []:
            if str(pattern).lower() in lowered:
                return True
        return False

    def run(self, source_dir: Path | None = None) -> CurationStats:
        """Process files in `source_dir` (defaults to `raw_vault/inbox/`).

        Idempotent: files whose SHA-256 hash already exists in the Curated
        Archive are skipped without duplicating records.
        """
        ensure_buckets(self.config.storage)
        scan_dir = source_dir or self.config.storage.raw_inbox_dir
        started_at = _utc_now_iso()

        files_scanned = 0
        files_ingested = 0
        files_skipped_duplicate = 0
        files_skipped_filtered = 0
        records_written = 0
        records_dropped_filtered = 0
        errors: list[str] = []

        if not scan_dir.exists():
            return CurationStats(errors=[f"Source directory does not exist: {scan_dir}"])

        drop_empty = bool(self.filters.get("drop_empty_messages", True))

        with CuratedArchiveDB(self.config.storage.archive_db_path) as db:
            for person in self.resolver.people:
                db.upsert_person(person)

            for path in sorted(p for p in scan_dir.rglob("*") if p.is_file()):
                files_scanned += 1
                if self._is_path_excluded(path):
                    files_skipped_filtered += 1
                    continue

                try:
                    digest = sha256_file(path)
                    if db.has_raw_sha256(digest):
                        files_skipped_duplicate += 1
                        continue

                    raw_id = f"raw-{digest[:12]}"
                    archive_name = f"{digest[:12]}-{path.name}"
                    archive_path = self.config.storage.raw_archive_dir / archive_name

                    if self.config.curator.preserve_source_copies and not archive_path.exists():
                        shutil.copy2(path, archive_path)

                    source_type, parsed_records = parse_file(path, raw_id, self.resolver)

                    kept_records = []
                    for rec in parsed_records:
                        if self._is_sender_excluded(rec.sender_raw):
                            records_dropped_filtered += 1
                            continue
                        if drop_empty and not rec.body.strip():
                            records_dropped_filtered += 1
                            continue
                        kept_records.append(rec)

                    raw_source = RawSource(
                        raw_id=raw_id,
                        source_type=source_type,
                        original_path=str(path),
                        archive_path=str(archive_path),
                        sha256=digest,
                        size_bytes=path.stat().st_size,
                        ingested_at=_utc_now_iso(),
                    )
                    db.insert_raw_source(raw_source)
                    db.insert_records(kept_records)
                    db.conn.commit()

                    files_ingested += 1
                    records_written += len(kept_records)
                except Exception as exc:  # pragma: no cover - defensive boundary
                    errors.append(f"{path}: {exc}")

            finished_at = _utc_now_iso()
            run_id = f"curate-{started_at.replace(':', '').replace('+', '_')}-{uuid.uuid4().hex[:8]}"
            db.record_curation_run(
                run_id=run_id,
                started_at=started_at,
                finished_at=finished_at,
                files_scanned=files_scanned,
                files_ingested=files_ingested,
                files_skipped_duplicate=files_skipped_duplicate,
                files_skipped_filtered=files_skipped_filtered,
                records_written=records_written,
                records_dropped_filtered=records_dropped_filtered,
                errors=errors,
            )

        return CurationStats(
            files_scanned=files_scanned,
            files_ingested=files_ingested,
            files_skipped_duplicate=files_skipped_duplicate,
            files_skipped_filtered=files_skipped_filtered,
            records_written=records_written,
            records_dropped_filtered=records_dropped_filtered,
            errors=errors,
        )
