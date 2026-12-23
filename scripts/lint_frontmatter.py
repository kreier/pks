#!/usr/bin/env python3
"""Lint YAML frontmatter in PKS Knowledge Base notes against frontmatter.md."""

from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML is required: pip install pyyaml")
    sys.exit(2)

TYPE_FOLDERS = {
    "person": "people",
    "topic": "topics",
    "summary": "summaries",
    "insight": "insights",
    "question": "questions",
}

COMMON_REQUIRED = [
    "id",
    "type",
    "title",
    "created",
    "status",
    "epistemic_layer",
    "sources",
    "tags",
    "related",
]

VALID_EPISTEMIC_LAYERS = {"fact", "summary", "inference"}
VALID_CONFIDENCE = {"high", "medium", "low"}
ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z)?)?$"
)


def parse_frontmatter(path: Path) -> tuple[dict | None, str | None]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, "missing frontmatter block (must start with '---')"
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, "malformed frontmatter block (missing closing '---')"
    try:
        fm = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        return None, f"invalid YAML: {exc}"
    if not isinstance(fm, dict):
        return None, "frontmatter did not parse to a mapping"
    return fm, None


def lint_file(path: Path, check_id_matches_filename: bool = True) -> list[str]:
    errors: list[str] = []
    fm, parse_err = parse_frontmatter(path)
    if parse_err or fm is None:
        return [parse_err or "unknown parse error"]

    note_type = fm.get("type")
    if note_type not in TYPE_FOLDERS:
        errors.append(f"invalid type '{note_type}', expected one of {sorted(TYPE_FOLDERS)}")

    for field in COMMON_REQUIRED:
        if field not in fm or fm[field] is None or fm[field] == "":
            errors.append(f"missing required field: {field}")

    layer = fm.get("epistemic_layer")
    if layer and layer not in VALID_EPISTEMIC_LAYERS:
        errors.append(f"invalid epistemic_layer '{layer}', expected one of {sorted(VALID_EPISTEMIC_LAYERS)}")

    if note_type == "insight":
        conf = fm.get("confidence")
        if conf not in VALID_CONFIDENCE:
            errors.append(f"insight note must set confidence in {sorted(VALID_CONFIDENCE)}")

    if check_id_matches_filename and fm.get("id") and str(fm["id"]) != path.stem:
        errors.append(f"id '{fm['id']}' does not match filename stem '{path.stem}'")

    for date_field in ("created", "updated"):
        val = fm.get(date_field)
        if isinstance(val, str) and not ISO_DATE_RE.match(val):
            errors.append(f"{date_field} '{val}' is not valid ISO 8601")

    return errors


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    repo_root = Path(__file__).resolve().parent.parent

    check_id = True
    if args:
        paths = [Path(a) for a in args]
    else:
        paths = []
        kb_dir = repo_root / "data" / "knowledge_base"
        if kb_dir.exists():
            paths.extend(sorted(kb_dir.rglob("*.md")))
        templates_dir = repo_root / "templates"
        if templates_dir.exists():
            check_id = False
            paths.extend(sorted(templates_dir.glob("*.md")))

    total_errors = 0
    for path in paths:
        if path.name == ".gitkeep":
            continue
        is_template = path.parent.name == "templates"
        errs = lint_file(path, check_id_matches_filename=check_id and not is_template)
        if errs:
            total_errors += len(errs)
            print(f"\n{path}")
            for err in errs:
                print(f"  - {err}")

    if total_errors:
        print(f"\n{total_errors} error(s) found.")
        return 1
    print(f"Checked {len(paths)} file(s), no errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
