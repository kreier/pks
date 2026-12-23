# ADR-004: Data Privacy and Configuration Decoupling

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

This repository is public source code, while a personal knowledge system stores
sensitive private correspondence, contacts, and API credentials.

## Decision

- Keep all three data buckets (`data/`), SQLite DBs, `.env`, and local config files (`config/settings.yml`, `config/identities.yml`, `config/filters.yml`) strictly git-ignored.
- Track only sanitized `*.example.*` templates and safe synthetic fixtures in `examples/sample_vault/`.
- Follow the `kreier/second-brain` principle: **code to configuration**, never hardcode personal paths, emails, or host endpoints.

## Consequences

- CI and new clones work out of the box using example configs and synthetic fixtures.
- Personal data remains strictly isolated from public git history.
