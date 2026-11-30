# M6/M7 retrieval and trend foundation

M6 retrieval combines deterministic lexical overlap with a pluggable semantic-scoring interface.
The default `TokenOverlapScorer` is deliberately reproducible and can be replaced by an embedding
index without changing the result contract. Results are filtered by source, niche, and date, and
each hit carries an evidence ID, source URL, and provenance fields for downstream citations.

The retrieval cache key includes the normalized query, filters, top-k, and retrieval version. Tie
breaking is stable by score, card ID, and evidence ID. This makes replay and regression evaluation
repeatable.

The evaluation artifact contains 20 handwritten queries. Every case requires an expected-term hit
and complete citation metadata; a failing case makes the evaluation fail. M7 aggregates cards by
niche and month and classifies each requested niche as rising, flat, saturated, or gap using
explicit deterministic thresholds.
