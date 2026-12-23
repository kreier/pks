"""Bucket layout management and SQLite Curated Archive storage."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from pks.config import StorageConfig
from pks.models import NOTE_TYPE_FOLDERS, CuratedRecord, Person, RawSource

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS raw_sources (
    raw_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    original_path TEXT NOT NULL,
    archive_path TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE,
    size_bytes INTEGER NOT NULL,
    ingested_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS people (
    person_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'contact'
);

CREATE TABLE IF NOT EXISTS identities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    value_raw TEXT NOT NULL,
    value_normalized TEXT NOT NULL,
    UNIQUE(channel, value_normalized),
    FOREIGN KEY (person_id) REFERENCES people(person_id)
);

CREATE TABLE IF NOT EXISTS records (
    record_id TEXT PRIMARY KEY,
    raw_id TEXT NOT NULL,
    source_type TEXT NOT NULL,
    timestamp TEXT,
    sender_raw TEXT NOT NULL,
    sender_person_id TEXT,
    recipients_json TEXT NOT NULL DEFAULT '[]',
    channel TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    word_count INTEGER NOT NULL DEFAULT 0,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (raw_id) REFERENCES raw_sources(raw_id),
    FOREIGN KEY (sender_person_id) REFERENCES people(person_id)
);

CREATE INDEX IF NOT EXISTS idx_records_raw_id ON records(raw_id);
CREATE INDEX IF NOT EXISTS idx_records_source_type ON records(source_type);
CREATE INDEX IF NOT EXISTS idx_records_sender_person ON records(sender_person_id);
CREATE INDEX IF NOT EXISTS idx_records_timestamp ON records(timestamp);

CREATE TABLE IF NOT EXISTS curation_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    files_scanned INTEGER NOT NULL,
    files_ingested INTEGER NOT NULL,
    files_skipped_duplicate INTEGER NOT NULL,
    files_skipped_filtered INTEGER NOT NULL,
    records_written INTEGER NOT NULL,
    records_dropped_filtered INTEGER NOT NULL,
    errors_json TEXT NOT NULL DEFAULT '[]'
);
"""


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file deterministically."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_buckets(storage: StorageConfig) -> None:
    """Create the three-bucket directory layout if it does not exist."""
    storage.raw_inbox_dir.mkdir(parents=True, exist_ok=True)
    storage.raw_archive_dir.mkdir(parents=True, exist_ok=True)
    storage.curated_archive_dir.mkdir(parents=True, exist_ok=True)
    storage.knowledge_base_dir.mkdir(parents=True, exist_ok=True)
    for folder in NOTE_TYPE_FOLDERS.values():
        (storage.knowledge_base_dir / folder).mkdir(parents=True, exist_ok=True)


class CuratedArchiveDB:
    """Deterministic SQLite store for Bucket 2 (Curated Archive)."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> CuratedArchiveDB:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def has_raw_sha256(self, digest: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM raw_sources WHERE sha256 = ?",
            (digest,),
        ).fetchone()
        return row is not None

    def upsert_person(self, person: Person) -> None:
        self.conn.execute(
            """
            INSERT INTO people (person_id, display_name, role)
            VALUES (?, ?, ?)
            ON CONFLICT(person_id) DO UPDATE SET
                display_name = excluded.display_name,
                role = excluded.role
            """,
            (person.person_id, person.display_name, person.role),
        )
        for channel, values in person.identifiers.items():
            for raw_value in values:
                normalized = raw_value.strip().lower()
                if not normalized:
                    continue
                self.conn.execute(
                    """
                    INSERT OR IGNORE INTO identities
                        (person_id, channel, value_raw, value_normalized)
                    VALUES (?, ?, ?, ?)
                    """,
                    (person.person_id, channel, raw_value.strip(), normalized),
                )
        self.conn.commit()

    def insert_raw_source(self, source: RawSource) -> None:
        self.conn.execute(
            """
            INSERT INTO raw_sources
                (raw_id, source_type, original_path, archive_path, sha256, size_bytes, ingested_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source.raw_id,
                source.source_type,
                source.original_path,
                source.archive_path,
                source.sha256,
                source.size_bytes,
                source.ingested_at,
            ),
        )

    def insert_records(self, records: list[CuratedRecord]) -> None:
        for rec in records:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO records (
                    record_id, raw_id, source_type, timestamp, sender_raw,
                    sender_person_id, recipients_json, channel, subject, body,
                    word_count, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.record_id,
                    rec.raw_id,
                    rec.source_type,
                    rec.timestamp,
                    rec.sender_raw,
                    rec.sender_person_id,
                    json.dumps(rec.recipients_raw),
                    rec.channel,
                    rec.subject,
                    rec.body,
                    rec.word_count,
                    json.dumps(rec.metadata, sort_keys=True),
                ),
            )

    def record_curation_run(
        self,
        run_id: str,
        started_at: str,
        finished_at: str,
        files_scanned: int,
        files_ingested: int,
        files_skipped_duplicate: int,
        files_skipped_filtered: int,
        records_written: int,
        records_dropped_filtered: int,
        errors: list[str],
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO curation_runs (
                run_id, started_at, finished_at, files_scanned, files_ingested,
                files_skipped_duplicate, files_skipped_filtered, records_written,
                records_dropped_filtered, errors_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                started_at,
                finished_at,
                files_scanned,
                files_ingested,
                files_skipped_duplicate,
                files_skipped_filtered,
                records_written,
                records_dropped_filtered,
                json.dumps(errors),
            ),
        )
        self.conn.commit()

    def get_summary_stats(self) -> dict[str, Any]:
        raw_count = self.conn.execute("SELECT COUNT(*) FROM raw_sources").fetchone()[0]
        rec_count = self.conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        people_count = self.conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]
        by_type = {
            row["source_type"]: row["cnt"]
            for row in self.conn.execute(
                "SELECT source_type, COUNT(*) AS cnt FROM records GROUP BY source_type ORDER BY source_type"
            ).fetchall()
        }
        return {
            "raw_sources": raw_count,
            "records": rec_count,
            "people": people_count,
            "records_by_source_type": by_type,
        }

    def count_records_for_person(
        self,
        person_id: str,
        source_type: str | None = None,
    ) -> int:
        if source_type:
            row = self.conn.execute(
                """
                SELECT COUNT(*) FROM records
                WHERE sender_person_id = ? AND source_type = ?
                """,
                (person_id, source_type),
            ).fetchone()
        else:
            row = self.conn.execute(
                "SELECT COUNT(*) FROM records WHERE sender_person_id = ?",
                (person_id,),
            ).fetchone()
        return int(row[0])

    def list_records(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT record_id, raw_id, source_type, timestamp, sender_raw,
                   sender_person_id, channel, subject, body, word_count
            FROM records
            ORDER BY COALESCE(timestamp, '') ASC, record_id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_channels_for_person(self, person_id: str) -> list[dict[str, str]]:
        rows = self.conn.execute(
            """
            SELECT DISTINCT channel, value_raw
            FROM identities
            WHERE person_id = ?
            ORDER BY channel, value_raw
            """,
            (person_id,),
        ).fetchall()
        return [{"channel": row["channel"], "value": row["value_raw"]} for row in rows]
