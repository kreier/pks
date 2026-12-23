"""Deterministic source file parsers for the Curator."""

from __future__ import annotations

import email
import email.policy
import re
from email.utils import parsedate_to_datetime
from pathlib import Path

import yaml

from pks.curator.identity import IdentityResolver
from pks.models import CuratedRecord, SourceType

# WhatsApp formats:
#   [23/12/2026, 14:05:12] Mike: Hey there
#   2026-12-23, 14:05 - Mike: Hey there
_WA_BRACKET_RE = re.compile(
    r"^\[(\d{1,2}/\d{1,2}/\d{2,4}),\s*(\d{1,2}:\d{2}(?::\d{2})?)\]\s*([^:]+?):\s*(.*)$"
)
_WA_DASH_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}),\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*-\s*([^:]+?):\s*(.*)$"
)


def _count_words(text: str) -> int:
    return len(text.split())


def detect_source_type(path: Path) -> SourceType:
    suffix = path.suffix.lower()
    if suffix == ".eml":
        return "email"
    if suffix == ".txt":
        sample = path.read_text(encoding="utf-8", errors="replace")[:2048]
        for line in sample.splitlines():
            if _WA_BRACKET_RE.match(line) or _WA_DASH_RE.match(line):
                return "whatsapp"
        return "document"
    if suffix == ".md":
        return "markdown"
    return "other"


def parse_file(
    path: Path,
    raw_id: str,
    resolver: IdentityResolver,
) -> tuple[SourceType, list[CuratedRecord]]:
    """Deterministically parse a single file into normalized CuratedRecord items."""
    source_type = detect_source_type(path)
    if source_type == "email":
        return source_type, _parse_eml(path, raw_id, resolver)
    if source_type == "whatsapp":
        return source_type, _parse_whatsapp(path, raw_id, resolver)
    if source_type == "markdown":
        return source_type, _parse_markdown(path, raw_id, resolver)
    return source_type, _parse_plain_document(path, raw_id, resolver)


def _parse_eml(path: Path, raw_id: str, resolver: IdentityResolver) -> list[CuratedRecord]:
    raw_bytes = path.read_bytes()
    msg = email.message_from_bytes(raw_bytes, policy=email.policy.default)
    sender = str(msg.get("From", "")).strip()
    recipients_header = str(msg.get("To", "")).strip()
    recipients = [r.strip() for r in recipients_header.split(",") if r.strip()]
    subject = str(msg.get("Subject", "")).strip()

    ts: str | None = None
    date_header = msg.get("Date")
    if date_header:
        try:
            ts = parsedate_to_datetime(str(date_header)).isoformat()
        except (TypeError, ValueError):
            ts = str(date_header).strip()

    body_part = msg.get_body(preferencelist=("plain", "html"))
    body = body_part.get_content().strip() if body_part else ""
    if not body and not msg.is_multipart():
        payload = msg.get_payload(decode=True)
        body = payload.decode("utf-8", errors="replace").strip() if payload else ""

    return [
        CuratedRecord(
            record_id=f"{raw_id}:0001",
            raw_id=raw_id,
            source_type="email",
            timestamp=ts,
            sender_raw=sender,
            sender_person_id=resolver.resolve(sender, "email"),
            recipients_raw=recipients,
            channel="email",
            subject=subject,
            body=body,
            word_count=_count_words(body),
            metadata={"message_id": str(msg.get("Message-ID", "")).strip()},
        )
    ]


def _normalize_wa_timestamp(date_str: str, time_str: str) -> str:
    if "-" in date_str:
        iso_date = date_str
    else:
        day, month, year = date_str.split("/")
        if len(year) == 2:
            year = f"20{year}"
        iso_date = f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    if time_str.count(":") == 1:
        time_str = f"{time_str}:00"
    return f"{iso_date}T{time_str}"


def _parse_whatsapp(path: Path, raw_id: str, resolver: IdentityResolver) -> list[CuratedRecord]:
    text = path.read_text(encoding="utf-8", errors="replace")
    records: list[CuratedRecord] = []
    current: dict[str, str] | None = None

    def flush() -> None:
        if current is None:
            return
        idx = len(records) + 1
        body = current["body"].strip()
        records.append(
            CuratedRecord(
                record_id=f"{raw_id}:{idx:04d}",
                raw_id=raw_id,
                source_type="whatsapp",
                timestamp=current["timestamp"],
                sender_raw=current["sender"],
                sender_person_id=resolver.resolve(current["sender"], "whatsapp"),
                recipients_raw=[],
                channel="whatsapp",
                subject=path.stem,
                body=body,
                word_count=_count_words(body),
                metadata={},
            )
        )

    for line in text.splitlines():
        match = _WA_BRACKET_RE.match(line) or _WA_DASH_RE.match(line)
        if match:
            flush()
            date_s, time_s, sender, body = match.groups()
            current = {
                "timestamp": _normalize_wa_timestamp(date_s, time_s),
                "sender": sender.strip(),
                "body": body,
            }
        elif current is not None:
            current["body"] += "\n" + line

    flush()
    return records


def _parse_markdown(path: Path, raw_id: str, resolver: IdentityResolver) -> list[CuratedRecord]:
    text = path.read_text(encoding="utf-8", errors="replace")
    frontmatter: dict[str, object] = {}
    body = text

    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            try:
                loaded = yaml.safe_load(parts[1])
                if isinstance(loaded, dict):
                    frontmatter = loaded
                body = parts[2].strip()
            except yaml.YAMLError:
                pass

    title = str(frontmatter.get("title", path.stem))
    author = str(frontmatter.get("author", "")).strip()
    created = frontmatter.get("created")
    timestamp = str(created) if created is not None else None

    return [
        CuratedRecord(
            record_id=f"{raw_id}:0001",
            raw_id=raw_id,
            source_type="markdown",
            timestamp=timestamp,
            sender_raw=author or "unknown",
            sender_person_id=resolver.resolve(author) if author else None,
            recipients_raw=[],
            channel="markdown",
            subject=title,
            body=body,
            word_count=_count_words(body),
            metadata={"tags": frontmatter.get("tags", [])},
        )
    ]


def _parse_plain_document(
    path: Path,
    raw_id: str,
    resolver: IdentityResolver,
) -> list[CuratedRecord]:
    body = path.read_text(encoding="utf-8", errors="replace").strip()
    return [
        CuratedRecord(
            record_id=f"{raw_id}:0001",
            raw_id=raw_id,
            source_type="document",
            timestamp=None,
            sender_raw="unknown",
            sender_person_id=resolver.resolve("unknown"),
            recipients_raw=[],
            channel="document",
            subject=path.stem,
            body=body,
            word_count=_count_words(body),
            metadata={},
        )
    ]
