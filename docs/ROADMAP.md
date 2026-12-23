# PKS Roadmap

Aligned with the initial development goals in [`README.md`](../README.md).

| Phase | Milestone | Scope |
|---|---|---|
| **Phase 1** | **Scaffold & Foundation** | Repo layout, config templates, 3-bucket storage, SQLite schema, initial Curator/Synthesizer/Companion skeletons, CLI, unit tests, docs, ADRs, CI |
| **Phase 2** | **Curator Expansion** | Add `.mbox`/IMAP email, Telegram/Signal exports, LLM chat transcripts (ChatGPT/Claude exports), PDF/document text extraction, attachment handling, and archive integrity verification |
| **Phase 3** | **Synthesizer & Search** | Add real LLM providers (`ollama`, `openai_compatible`), per-topic/per-person incremental synthesis, SQLite FTS5 + embedding semantic index, Workboard task loop |
| **Phase 4** | **Companion Interface** | Natural-language tool-calling over Curated Archive SQL + Knowledge Base retrieval, interactive CLI chat, optional Telegram bot adapter |
| **Phase 5** | **Operations & Backup** | Automated backup/restore commands, incremental re-curation when rules change, evaluation fixtures, and deployment docs |
