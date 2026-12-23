# ADR-001: Three-Bucket Data Architecture

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

Personal knowledge comes from heterogeneous, imperfect sources (emails, chats,
documents, LLM transcripts). Relying solely on AI-generated summaries destroys
original context and makes exact queries unreliable.

## Decision

Organize all PKS data into three strictly separated buckets:

1. **Raw Vault** (`raw_vault/`) — immutable original files keyed by SHA-256.
2. **Curated Archive** (`curated_archive/`) — deterministic, normalized SQLite records with resolved identities and provenance links.
3. **Knowledge Base** (`knowledge_base/`) — AI-enriched Markdown notes with validated YAML frontmatter.

## Consequences

- Parsers and LLMs can be upgraded and re-run safely from the Raw Vault.
- Exact questions ("how many messages?") never depend on LLM memory.
- Derived notes remain human-readable and compatible with tools like Obsidian.
