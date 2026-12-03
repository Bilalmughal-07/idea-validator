# Retrieval and trend verification — 2026-12-03

## Implemented controls

- Index manifests now include a schema version, snapshot SHA-256, source counts, stable-ID and
  canonical-URL checks, index/card-count consistency, and citation-metadata coverage.
- The retrieval runner compares current total cases, passed cases, citation coverage, and the
  current all-case gate against `eval/retrieval/baseline.json`; it writes a separate report and
  never overwrites the committed baseline.
- The runner supports evaluating an actual JSONL snapshot in addition to the deterministic fixture.
- Trend reports include snapshot hash, source counts, date coverage, tag coverage, and monthly
  classifications.
- Existing source/niche/date filters, stable tie-breaking, evidence IDs, and the hash-collision
  rejection guard remain covered by tests.

## Executed results

| Check | Result |
|---|---|
| Deterministic 20-query fixture | 20/20; citation coverage 1.0; baseline gate passed |
| Legacy 1,500-card snapshot actual query run | 6/20; citation metadata for returned hits complete; baseline gate failed honestly |
| Legacy index rebuild | 1,500 cards, 1,526 chunks, 6,256 keyword terms, 1,526 vectors, dimension 256 |
| Index integrity | Stable IDs and canonical URLs valid; citation metadata failed because 298 GitHub cards lack publication dates |
| Legacy trend rebuild | 1,500 cards, 1,202 dated cards, all cards tagged, 11 requested niche classifications emitted |
| Hash-collision regression | Passed in retrieval API tests; unrelated hash-only hits are not cited |

## Acceptance boundary

The 20-query fixture is a regression harness, not proof that the live corpus satisfies every query.
The actual legacy-corpus gate is below baseline and the snapshot predates the GitHub publication-date
fix. Final RAG/trend acceptance remains pending the refreshed 1,500-card snapshot and a documented
quality decision for any query cases that remain unsupported by permitted public data.
