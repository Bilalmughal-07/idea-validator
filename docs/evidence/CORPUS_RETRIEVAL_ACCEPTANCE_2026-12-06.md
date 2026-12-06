# Corpus and retrieval acceptance — 2026-12-06

## Executed command

The repository collector was run in Docker with its allowlisted M5 transport:

```text
python -m scripts.collect_corpus --target 1500 --max-runtime-seconds 300 \
  --min-interval 0.15 --timeout 15 \
  --metrics-output data/local/corpus/collection-metrics.json \
  --manifest-output data/local/corpus/cards.manifest.json
```

The resulting snapshot is local runtime evidence and is intentionally not committed to Git because
the corpus is reproducible public-source data. The manifest and hash bind the evidence to the exact
snapshot used by the acceptance commands.

## Collection result

| Field | Result |
|---|---:|
| Cards written | 1,500 |
| Cards seen | 1,587 |
| Duplicates removed | 87 |
| Sources | Hacker News, GitHub, Dev.to |
| Source counts | Dev.to 777; GitHub 624; Hacker News 99 |
| Snapshot SHA-256 | `8dec805e8c65408618e999405174ed3b831fa249aee5e49c5bf9fbe7fd44cb9e` |
| Collection start | `2026-12-06T08:18:15Z` |
| Collection finish | `2026-12-06T08:21:36Z` |

The collector recorded GitHub HTTP failures and retries without weakening the count or provenance
gate. All three sources still contributed records.

## Audit result

```text
python -m scripts.audit_corpus data/local/corpus/cards.jsonl \
  --manifest data/local/corpus/cards.manifest.json \
  --report docs/evidence/collection-audit-2026-12-06.json
```

Passed checks: 1,500-card minimum, three-source minimum, reproducible manifest, unique canonical
URLs, unique card IDs, complete provenance, valid dates, publication-before-fetch ordering, stable
IDs, non-empty text, sanitized text, and secret-free fields.

## Retrieval result

```text
python -m scripts.evaluate_retrieval \
  --input data/local/corpus/cards.jsonl \
  --report docs/evidence/retrieval-acceptance-2026-12-06.json
```

Result: **20/20 cases passed; quality gate true; citation coverage 100%.**

The rebuilt index passed its manifest checks with 1,500 cards, 1,517 chunks, 8,941 keyword terms,
1,517 vectors of dimension 256, stable IDs, complete citation metadata, and zero duplicates.

## Trend result

The deterministic trend report was rebuilt from the same hash-bound snapshot. All 1,500 cards had
valid publication dates and niche tags, with 100% date coverage and the requested monthly trend
series. The report remains a deterministic snapshot analysis, not a claim about future market
behavior.
