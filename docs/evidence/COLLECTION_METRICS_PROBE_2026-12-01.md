# Collection metrics probe

A bounded live probe on 2026-12-01 collected five cards while guaranteeing coverage of all three
approved sources. The secret-free metrics report recorded five cards seen/written, zero duplicates,
six successful network requests, and no failures:

| Source | Requests | Successes |
| --- | ---: | ---: |
| Hacker News | 4 | 4 |
| GitHub | 1 | 1 |
| Dev.to | 1 | 1 |

This is an observability probe, not the 1,500-card corpus evidence. The full corpus count is
recorded separately in `CORPUS_AUDIT_2026-12-01.json`.
