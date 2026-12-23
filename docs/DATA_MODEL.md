# PKS Data Model

Canonical schema for all three data buckets.

## Bucket 1: Raw Vault (`data/raw_vault/`)

- `inbox/` — Drop zone for newly imported source files.
- `archive/` — Immutable copies named `<sha256[:12]>-<original_filename>`.

Each archived file gets a `raw_id` of `raw-<sha256[:12]>`.

## Bucket 2: Curated Archive (`data/curated_archive/archive.db`)

SQLite tables initialized by `src/pks/storage.py`:

- **`raw_sources`**: `raw_id` (PK), `source_type`, `original_path`, `archive_path`, `sha256` (UNIQUE), `size_bytes`, `ingested_at`.
- **`people`**: `person_id` (PK), `display_name`, `role`.
- **`identities`**: `id` (PK), `person_id` (FK), `channel`, `value_raw`, `value_normalized`, UNIQUE(`channel`, `value_normalized`).
- **`records`**: `record_id` (PK, `<raw_id>:<seq:04d>`), `raw_id` (FK), `source_type`, `timestamp` (ISO 8601), `sender_raw`, `sender_person_id` (FK, nullable), `recipients_json`, `channel`, `subject`, `body`, `word_count`, `metadata_json`.
- **`curation_runs`**: `run_id` (PK), `started_at`, `finished_at`, `files_scanned`, `files_ingested`, `files_skipped_duplicate`, `files_skipped_filtered`, `records_written`, `records_dropped_filtered`, `errors_json`.

## Bucket 3: Knowledge Base (`data/knowledge_base/`)

Markdown files organized by note type (`people/`, `topics/`, `summaries/`,
`insights/`, `questions/`). Full YAML frontmatter schema is defined in
[`frontmatter.md`](../frontmatter.md) and validated by
[`scripts/lint_frontmatter.py`](../scripts/lint_frontmatter.py).
