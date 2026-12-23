---
playbook_version: "1.0"
updated: "2026-12-23"
---

# Synthesis Playbook

The persistent instruction set that governs how the **Synthesizer** transforms
normalized records from the **Curated Archive** into enriched notes inside the
**Knowledge Base**.

## 1. Objectives

1. Distill conversations, emails, and documents into concise, retrievable notes.
2. Identify recurring topics, people, decisions, and unresolved questions.
3. Discover cross-source connections without inventing unsupported claims.
4. Keep every AI-generated claim clearly separated from deterministic facts.

## 2. Grounding & Epistemic Rules

- **Facts vs. Interpretations:** Never overwrite or restate counts/dates from memory; pull exact metrics from the Curated Archive SQLite database.
- **Provenance First:** Every important claim must cite at least one `source` reference (`raw_id`, `record_id`, or archive SHA-256 prefix).
- **Explicit Uncertainty:** Mark inferred conclusions with `epistemic_layer: inference` and `confidence: low | medium | high`. State what evidence is missing.
- **Non-Destructive:** Immutable `summary` notes are never edited in place. Create a superseding note if new data changes an earlier conclusion.

## 3. Standard Synthesis Workflow

1. Read pending items in `synthesis/workboard.md`.
2. Query un-synthesized records from the Curated Archive.
3. Generate candidate notes using templates from `templates/`.
4. Validate frontmatter against `frontmatter.md`.
5. Write outputs to `knowledge_base/<type_folder>/`.
6. Update `synthesis/workboard.md` with new open questions or completed tasks.
7. Append a run entry to `synthesis/log.md` (records read, notes written, model, playbook version).

## 4. Quality Checklist

- [ ] Does every note pass `scripts/lint_frontmatter.py`?
- [ ] Are exact facts separated from interpretations?
- [ ] Are provenance IDs attached?
- [ ] Are private personal identifiers kept out of the public git repository?
