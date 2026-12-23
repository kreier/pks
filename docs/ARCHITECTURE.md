# PKS System Architecture

This document expands on [`README.md`](../README.md) with concrete repository
boundaries, data flows, and extension points.

## Overview: Three Buckets, Three Actors

```text
External Sources (.eml, WhatsApp .txt, .md, transcripts, documents)
   │
   ▼
[ Bucket 1: Raw Vault ]        data/raw_vault/{inbox,archive}/
   │  Immutable originals keyed by SHA-256
   ▼
[ Actor 1: Curator ]           src/pks/curator/
   │  Deterministic parsing, filtering, identity resolution, provenance
   ▼
[ Bucket 2: Curated Archive ]  data/curated_archive/archive.db (SQLite)
   │  Normalized records, resolved identities, exact counts & timestamps
   ▼
[ Actor 2: Synthesizer ]       src/pks/synthesizer/  ◄── synthesis/playbook.md
   │  AI/LLM summaries, topics, insights, questions  ◄── synthesis/workboard.md
   │  Appends run history to synthesis/log.md
   ▼
[ Bucket 3: Knowledge Base ]   data/knowledge_base/{people,topics,summaries,insights,questions}/
   │  Markdown notes with validated YAML frontmatter (frontmatter.md)
   ▼
[ Actor 3: Companion ]         src/pks/companion/
   │  Hybrid retrieval: exact SQL queries + Knowledge Base search
   ▼
CLI (`pks ask`) / Future Chat & Telegram Interface
```

## Component Boundaries

| Component | Module / Path | Responsibility | Determinism |
|---|---|---|---|
| Config | `src/pks/config.py` | Load YAML config + env overrides; no hardcoded paths or secrets | Deterministic |
| Storage | `src/pks/storage.py` | Bucket directory creation, SHA-256 hashing, SQLite schema & queries | Deterministic |
| Curator | `src/pks/curator/` | Scan, deduplicate, parse, resolve identities, filter, archive | Deterministic |
| Synthesizer | `src/pks/synthesizer/` | Prompted LLM enrichment guided by Playbook & Workboard | Stochastic (AI), provenance-linked |
| Companion | `src/pks/companion/` | Answer natural-language queries with exact DB + KB grounding | Hybrid |
| CLI | `src/pks/cli.py` | Unified `pks` entry point (`init`, `curate`, `stats`, `synthesize`, `ask`, `status`) | — |
| Linter | `scripts/lint_frontmatter.py` | Enforce `frontmatter.md` schema on notes and templates | Deterministic |

## Lessons Incorporated from `kreier/second-brain`

- Externalized, git-ignored data directory with safe synthetic fixtures in-repo.
- Single source of truth `frontmatter.md` + `templates/` + automated frontmatter linter.
- Immutable raw archive rule (`raw_vault/archive/` is read-only after ingestion).
- Mutability rules by note type (`summary` notes are immutable and superseded rather than overwritten).
- Hardware-agnostic configuration via `config/settings.example.yml` + `.env.example`.
- Living documentation system (`docs/STATUS.md`, `docs/ROADMAP.md`, `docs/decisions/ADR-*.md`, `AGENT.md`).
