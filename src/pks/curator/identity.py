"""Deterministic identity resolution across channels."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from pks.models import Person

_EMAIL_ANGLE_RE = re.compile(r"<([^>]+)>")
_PHONE_CLEAN_RE = re.compile(r"[^\d+]")


def normalize_identifier(value: str, channel: str = "") -> str:
    """Normalize an email, phone number, handle, or display name."""
    text = value.strip()
    match = _EMAIL_ANGLE_RE.search(text)
    if match:
        text = match.group(1).strip()
    lowered = text.lower()
    if channel == "phone" or (lowered.startswith("+") and any(c.isdigit() for c in lowered)):
        return _PHONE_CLEAN_RE.sub("", lowered)
    return lowered


class IdentityResolver:
    """Maps raw sender strings to canonical person IDs using YAML rules."""

    def __init__(self, people: list[Person] | None = None) -> None:
        self.people: list[Person] = people or []
        self._index: dict[str, str] = {}
        for person in self.people:
            self._index[normalize_identifier(person.display_name)] = person.person_id
            for channel, values in person.identifiers.items():
                for val in values:
                    norm = normalize_identifier(val, channel)
                    if norm:
                        self._index[norm] = person.person_id

    @classmethod
    def from_yaml(cls, path: Path) -> IdentityResolver:
        if not path.exists():
            return cls([])
        data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        people: list[Person] = []
        for item in data.get("people", []) or []:
            identifiers = {
                str(k): [str(v) for v in (vs or [])]
                for k, vs in (item.get("identifiers", {}) or {}).items()
            }
            people.append(
                Person(
                    person_id=str(item["id"]),
                    display_name=str(item.get("display_name", item["id"])),
                    role=str(item.get("role", "contact")),
                    identifiers=identifiers,
                )
            )
        return cls(people)

    def resolve(self, raw_sender: str, channel: str = "") -> str | None:
        """Return canonical person_id if known, otherwise None."""
        if not raw_sender:
            return None
        norm = normalize_identifier(raw_sender, channel)
        if norm in self._index:
            return self._index[norm]
        # Fallback: strip quotes or trailing display name
        bare = raw_sender.strip().strip('"').strip("'").lower()
        return self._index.get(bare)
