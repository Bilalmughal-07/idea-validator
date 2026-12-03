# Corpus and source-policy verification — 2026-12-03

## Local implementation

- Collection output is sorted by source and canonical URL before serialization.
- Each collection writes a `idea-validator.corpus-manifest/v1` file containing the snapshot
  SHA-256, record count, source counts, field inventory, and safe collection metadata.
- Auditing validates required source/external-ID/URL/publication/fetch fields, parseable timestamps,
  publication-before-fetch ordering, stable IDs, canonical URL uniqueness, non-empty text,
  sanitized instruction-like text, secret-looking field names, and manifest binding.
- GitHub connector records the public repository `created_at` as its publication time.
- Connectors and the direct M5 fetch boundary retry transient transport errors with bounded
  exponential backoff while preserving the allow-list, User-Agent, rate limit, cache, timeout,
  metrics, and sanitizer controls.

## Executed evidence

The bounded live probe used the three approved public APIs and produced 7 cards:

| Source | Cards | Network requests | Failures |
|---|---:|---:|---:|
| Hacker News | 5 | 6 | 0 |
| GitHub | 1 | 1 | 0 |
| Dev.to | 1 | 1 | 0 |

The manifest-bound audit passed card count, three-source coverage, publication/fetch dates,
stable IDs, canonical URL uniqueness, sanitization, secret-free fields, and the manifest SHA-256
check. The final probe artifact is ignored under `data/local/corpus/task34-probe-final*`; its
verified snapshot SHA-256 is
`2a43c34fde6df6479394cdc7af7af54a00489a1a320674ee9bf4f024c0008acc`.

## Remaining evidence boundary

The historical 1,500-card local snapshot has 298 GitHub records without publication dates because
it predates the connector fix. A separate 1,500-card recollection was started into an ignored
artifact but did not finish before the bounded runtime limit and was stopped before any result was
written. Therefore the 1,500-card requirement is not marked verified in this evidence record.
