# ADR-003: Epistemic Separation and Provenance

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

AI-generated summaries and inferences are valuable for discovery, but they can
hallucinate or blur the line between observed fact and interpretation.

## Decision

- Every Knowledge Base note declares `epistemic_layer: fact | summary | inference` in YAML frontmatter (validated by `scripts/lint_frontmatter.py`).
- Every note cites supporting Curated Archive IDs in `sources:`.
- `insight` notes must declare `confidence: high | medium | low`.
- `summary` notes are immutable; updates create a new note linked via `supersedes` / `superseded_by`.

## Consequences

- Readers and the Companion can always distinguish verified archive data from AI interpretation.
- Conclusions can be audited and revisited as new sources arrive.
