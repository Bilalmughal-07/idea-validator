# RAG Requirements

- [ ] Ingestion is repeatable, deduplicates by stable identity/URL/content and retains provenance.
- [ ] At least 1,500 unique idea cards from at least three sources are counted from actual data.
- [ ] Text is chunked without losing card IDs; embeddings and keyword indexes are built.
- [ ] Keyword, semantic, hybrid retrieval and reranking are implemented.
- [ ] Search filters by date, source and niche.
- [ ] Retrieval returns evidence IDs, quotes, URLs and freshness metadata.
- [ ] At least 20 handwritten queries have judged relevance and a baseline result.
- [ ] CI fails when retrieval quality drops below the recorded baseline.
