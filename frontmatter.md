# frontmatter.md

Single source of truth for Knowledge Base note frontmatter (Bucket 3).
Any script, Synthesizer run, or AI agent writing to `knowledge_base/` must
validate against this schema before saving a file.

`schema_version: 1`

## Note type enum and mutability

| `type` | Folder | Mutable | Purpose |
|---|---|---|---|
| `person` | `knowledge_base/people/` | yes | Synthesized profile and interaction context for a resolved identity |
| `topic` | `knowledge_base/topics/` | yes | Recurring themes, subjects, and cross-source links |
| `summary` | `knowledge_base/summaries/` | no | Immutable snapshot summary of a conversation, thread, or source |
| `insight` | `knowledge_base/insights/` | yes | AI-inferred pattern, connection, or hypothesis with explicit uncertainty |
| `question` | `knowledge_base/questions/` | yes | Open question requiring follow-up or future evidence |

Adding a new `type`: update this table first, add a matching template under
`templates/`, update `scripts/lint_frontmatter.py`, then use it.

## Epistemic separation rule

Every note must keep **observed facts** (backed by Curated Archive records)
distinct from **AI-generated interpretations** (inferences, summaries, hypotheses):

- `epistemic_layer: fact | summary | inference`
- `confidence: high | medium | low` (required for `insight` notes)
- `sources:` list of Curated Archive IDs (`raw_id` / `record_id` / SHA-256 prefix)

## Fields common to all notes

```yaml
---
id: topic-solar-inverter-sizing       # unique, stable slug matching filename minus .md
type: topic                           # person | topic | summary | insight | question
title: Solar Inverter Sizing
created: 2026-12-23T17:50:00+07:00    # ISO 8601
updated: 2026-12-23T17:50:00+07:00    # bump on every edit (mutable types only)
status: active                        # draft | active | resolved | superseded | archived
epistemic_layer: summary              # fact | summary | inference
sources: []                           # list of Curated Archive provenance refs
tags: []                              # lowercase kebab-case tags
related: []                           # wikilinks or note ids
---
```

## Immutable notes (`summary`)

Never edit an existing `summary` note in place. If new source material updates
the summary, write a new note and link the pair using `supersedes:` and
`superseded_by:`.
