# Retrieval index evidence

The retrieval index was rebuilt from the live 1,500-card local snapshot on 2026-12-01:

| Metric | Count |
| --- | ---: |
| Cards | 1,500 |
| Chunks | 1,526 |
| Keyword terms | 6,256 |
| Sparse vectors | 1,526 |
| Vector dimension | 256 |
| Duplicate cards during ingestion | 0 |

The rebuild retained `evidence_id`, source, URL, and publication-date fields for citations. The
machine-readable result is [RETRIEVAL_INDEX_2026-12-01.json](RETRIEVAL_INDEX_2026-12-01.json).
Index counts demonstrate reproducible construction; the separate 20-query evaluation remains the
ranking-quality gate.
