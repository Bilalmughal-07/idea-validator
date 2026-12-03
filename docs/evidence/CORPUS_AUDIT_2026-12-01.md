# Corpus audit evidence

The live collection run on 2026-12-01 produced 1,500 cards from three approved public sources:

| Source | Cards |
| --- | ---: |
| Hacker News | 487 |
| GitHub | 298 |
| Dev.to | 715 |
| Total | 1,500 |

The audit passed minimum count and source coverage, unique canonical URLs, unique stable card IDs,
complete source/external-ID/URL/fetch-date provenance, stable-ID recomputation, and non-empty text.
The machine-readable result is [CORPUS_AUDIT_2026-12-01.json](CORPUS_AUDIT_2026-12-01.json).

The raw JSONL snapshot is intentionally retained under the ignored local path
`data/local/corpus/cards.jsonl` rather than committed to Git. It must be archived with the final
submission evidence if the course requires the source snapshot itself.
