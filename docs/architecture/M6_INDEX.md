# M6 retrieval index

The retrieval service builds two deterministic indexes from the ingested chunks:

- `KeywordIndex` stores an inverted token-to-chunk map for bounded lexical candidate selection.
- `SparseEmbeddingIndex` stores 256-dimensional signed hashed-token vectors and scores candidates
  with cosine similarity. It is credential-free and replaceable by a model-backed embedding index.

The hashed-vector fallback ranks evidence that shares a query term in its text, title or summary.
A positive cosine score from a shared hash bucket alone is insufficient to cite a result. A
configured semantic scorer can still retrieve relevant evidence without exact term overlap.

`HybridRetriever.refresh_indexes()` rebuilds both indexes after ingestion and clears the retrieval
cache. `index_stats` exposes card, chunk, keyword, and vector counts for evidence. The manifest
command rebuilds the ingestion/index path from a JSONL snapshot:

```text
python -m scripts.build_index_manifest data/local/corpus/cards.jsonl \
  --output data/local/corpus/index-manifest.json
```

The index manifest records the snapshot SHA-256, source counts, stable-ID/URL uniqueness,
card-count consistency, and citation-metadata coverage. A manifest with `quality.passed: false`
is evidence of an incomplete snapshot, not a successful retrieval gate.

The 20-query retrieval gate remains the semantic-quality check; index counts alone do not prove
ranking quality.
