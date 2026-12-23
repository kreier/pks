# AGENT.md — Operating Instructions for AI Coding Agents

## Before Making Changes

1. Read [`README.md`](README.md).
2. Read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
3. Read [`docs/STATUS.md`](docs/STATUS.md) and [`docs/ROADMAP.md`](docs/ROADMAP.md).
4. Run the existing test suite (`PYTHONPATH=src python3 -m unittest discover -s tests`) and frontmatter linter (`python3 scripts/lint_frontmatter.py`).

## Hard Invariants

1. **Never commit personal data or secrets** — real sources, SQLite databases, Knowledge Base notes, and local `config/*.yml` files live outside git (see `.gitignore`). Only safe synthetic fixtures belong in `examples/sample_vault/`.
2. **Never edit or delete files in `raw_vault/archive/`** — Raw Vault archive copies are immutable and keyed by SHA-256.
3. **Separate deterministic facts from AI interpretations** — counts, timestamps, identity mappings, and provenance belong in the **Curator** / **Curated Archive**; summaries, topics, and inferences belong in the **Synthesizer** / **Knowledge Base**.
4. **Maintain provenance** — every normalized record links to its `raw_id`, and every Knowledge Base note cites supporting `sources`.
5. **Validate note frontmatter** — any note written to `knowledge_base/` must pass `scripts/lint_frontmatter.py` and conform to [`frontmatter.md`](frontmatter.md).
6. **Code to configuration** — never hardcode personal paths, emails, API keys, or host IPs into source code. Read from `config/settings.yml` / environment variables.
7. **Record architectural changes as ADRs** — add a file under `docs/decisions/` before changing core bucket boundaries or schemas.

## Directory Permissions for Vault Operations

| Path | Allowed Actions |
|---|---|
| `data/raw_vault/inbox/` | Read; Curator copies verbatim to `archive/` |
| `data/raw_vault/archive/` | **Read only** (immutable) |
| `data/curated_archive/` | Written deterministically by Curator only |
| `data/knowledge_base/` | Written by Synthesizer (immutable `summary` notes; mutable `person`/`topic`/`insight`/`question`) |
| `synthesis/log.md` | Append only |
| `examples/sample_vault/` | Safe synthetic test fixtures only |

## Commit Conventions

- `feat(curator): ...`
- `feat(synthesizer): ...`
- `feat(companion): ...`
- `docs: ...`
- `test: ...`
- `chore: ...`
