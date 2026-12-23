"""Core data models for the three PKS buckets."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

SourceType = Literal["email", "whatsapp", "markdown", "llm_transcript", "document", "other"]
NoteType = Literal["person", "topic", "summary", "insight", "question"]
EpistemicLayer = Literal["fact", "summary", "inference"]

NOTE_TYPE_FOLDERS: dict[str, str] = {
    "person": "people",
    "topic": "topics",
    "summary": "summaries",
    "insight": "insights",
    "question": "questions",
}


@dataclass(frozen=True)
class RawSource:
    """Immutable metadata describing a file stored in the Raw Vault (Bucket 1)."""

    raw_id: str
    source_type: SourceType
    original_path: str
    archive_path: str
    sha256: str
    size_bytes: int
    ingested_at: str


@dataclass(frozen=True)
class Person:
    """Canonical identity resolved across channels by the Curator."""

    person_id: str
    display_name: str
    role: str = "contact"
    identifiers: dict[str, list[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class CuratedRecord:
    """Normalized, provenance-linked record stored in the Curated Archive (Bucket 2)."""

    record_id: str
    raw_id: str
    source_type: SourceType
    timestamp: str | None
    sender_raw: str
    sender_person_id: str | None
    recipients_raw: list[str] = field(default_factory=list)
    channel: str = ""
    subject: str = ""
    body: str = ""
    word_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CurationStats:
    """Deterministic summary of a Curator pipeline run."""

    files_scanned: int = 0
    files_ingested: int = 0
    files_skipped_duplicate: int = 0
    files_skipped_filtered: int = 0
    records_written: int = 0
    records_dropped_filtered: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class KnowledgeNote:
    """AI-enriched note stored in the Knowledge Base (Bucket 3)."""

    note_id: str
    note_type: NoteType
    title: str
    epistemic_layer: EpistemicLayer
    body: str
    sources: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    related: list[str] = field(default_factory=list)
    confidence: str | None = None
    status: str = "active"
