# ADR-002: Deterministic Curator with SQLite Curated Archive

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

Stage 1 (Curator) must be reproducible, idempotent, inspectable, and runnable on
a single local machine without heavy infrastructure.

## Decision

Implement the Curator in Python writing to a local SQLite database
(`curated_archive/archive.db`) with SHA-256 deduplication on `raw_sources` and
deterministic `record_id` keys (`<raw_id>:<seq:04d>`).

## Consequences

- Zero external database server required to start using PKS.
- Re-running the Curator on identical inputs produces zero duplicates.
- SQLite provides clean SQL aggregation and a straightforward path to FTS5 later.
