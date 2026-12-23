"""Hybrid Companion interface combining deterministic SQL queries with KB search."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pks.config import PKSConfig
from pks.storage import CuratedArchiveDB


class Companion:
    """Answers questions using exact Curated Archive queries and Knowledge Base notes."""

    def __init__(self, config: PKSConfig) -> None:
        self.config = config

    def exact_stats(self) -> dict[str, Any]:
        """Return deterministic totals from the Curated Archive."""
        if not self.config.storage.archive_db_path.exists():
            return {"raw_sources": 0, "records": 0, "people": 0, "records_by_source_type": {}}
        with CuratedArchiveDB(self.config.storage.archive_db_path) as db:
            return db.get_summary_stats()

    def count_person_messages(
        self,
        person_id: str,
        source_type: str | None = None,
    ) -> dict[str, Any]:
        """Return deterministic message count and known channels for a resolved person."""
        if not self.config.storage.archive_db_path.exists():
            return {"person_id": person_id, "source_type": source_type, "count": 0, "channels": []}
        with CuratedArchiveDB(self.config.storage.archive_db_path) as db:
            return {
                "person_id": person_id,
                "source_type": source_type,
                "count": db.count_records_for_person(person_id, source_type),
                "channels": db.get_channels_for_person(person_id),
            }

    def search_knowledge_base(self, query: str, limit: int | None = None) -> list[dict[str, str]]:
        """Keyword search over Markdown notes in Bucket 3 (Knowledge Base)."""
        kb_dir = self.config.storage.knowledge_base_dir
        if not kb_dir.exists():
            return []
        max_results = limit or self.config.companion.default_search_limit
        needle = query.strip().lower()
        hits: list[dict[str, str]] = []

        for path in sorted(kb_dir.rglob("*.md")):
            text = path.read_text(encoding="utf-8", errors="replace")
            if not needle or needle in text.lower():
                snippet = " ".join(text.split())[:180]
                hits.append(
                    {
                        "path": str(path),
                        "note_id": path.stem,
                        "snippet": snippet,
                    }
                )
                if len(hits) >= max_results:
                    break
        return hits

    def answer(self, question: str) -> str:
        """Simple rule-based router demonstrating exact-query + KB retrieval grounding."""
        lowered = question.lower()
        if "how many" in lowered or "count" in lowered:
            stats = self.exact_stats()
            by_type = ", ".join(f"{k}: {v}" for k, v in stats["records_by_source_type"].items())
            return (
                f"[Curated Archive — exact] {stats['records']} total record(s) across "
                f"{stats['raw_sources']} raw source(s) ({by_type or 'no records yet'})."
            )

        hits = self.search_knowledge_base(question)
        if not hits:
            return (
                "[Knowledge Base] No matching notes found yet. "
                "Try running `pks curate` and `pks synthesize` first."
            )
        lines = ["[Knowledge Base — matching notes]"]
        for hit in hits:
            lines.append(f"- `{hit['note_id']}`: {hit['snippet']}")
        return "\n".join(lines)
