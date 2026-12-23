# PKS — Project Status

**Version:** `0.1.0-dev`  
**Last Updated:** `2026-12-23`  
**Current Phase:** Phase 1 — Scaffold & Foundation

## Phase Overview

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Scaffold & Foundation | **Complete (initial scaffold)** |
| Phase 2 | Curator Expansion | Planned |
| Phase 3 | Synthesizer & Search | Planned |
| Phase 4 | Companion Interface | Planned |
| Phase 5 | Operations & Backup | Planned |

## Completed in Initial Scaffold

- [x] Config templates (`config/settings.example.yml`, `config/identities.example.yml`, `config/filters.example.yml`, `.env.example`)
- [x] Privacy-first `.gitignore` blocking `data/`, SQLite DBs, and local configs
- [x] Three-bucket data model and SQLite Curated Archive schema (`src/pks/models.py`, `src/pks/storage.py`)
- [x] Deterministic Curator with SHA-256 deduplication, archive copy preservation, identity resolution, and parsers for `.eml`, WhatsApp `.txt`, and `.md` (`src/pks/curator/`)
- [x] Synthesizer skeleton with `MockLLMProvider`, versioned `synthesis/playbook.md`, `synthesis/workboard.md`, and append-only `synthesis/log.md`
- [x] Knowledge Base schema (`frontmatter.md`), templates (`templates/`), and frontmatter linter (`scripts/lint_frontmatter.py`)
- [x] Companion skeleton combining exact Curated Archive SQL counts with Knowledge Base keyword search (`src/pks/companion/`)
- [x] Unified `pks` CLI (`src/pks/cli.py`)
- [x] Safe synthetic fixtures (`examples/sample_vault/`) and automated tests (`tests/`)
- [x] Documentation system (`AGENT.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/ROADMAP.md`, `docs/decisions/ADR-001..004`)
- [x] CI workflow (`.github/workflows/ci.yml`)

## Immediate Next Steps

1. Add parsers for `.mbox` email archives and LLM conversation JSON exports.
2. Add SQLite FTS5 full-text search index over `records` and Knowledge Base notes.
3. Implement `ollama` and `openai_compatible` providers in `src/pks/synthesizer/`.
