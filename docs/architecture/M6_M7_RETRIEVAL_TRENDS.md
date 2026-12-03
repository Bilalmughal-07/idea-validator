# M6/M7 retrieval and trend foundation

M6 retrieval combines deterministic lexical overlap with a pluggable semantic-scoring interface.
The default `TokenOverlapScorer` is deliberately reproducible and can be replaced by an embedding
index without changing the result contract. Results are filtered by source, niche, and date, and
each hit carries an evidence ID, source URL, and provenance fields for downstream citations.

The retrieval cache key includes the normalized query, filters, top-k, and retrieval version. Tie
breaking is stable by score, card ID, and evidence ID. This makes replay and regression evaluation
repeatable.

The evaluation artifact contains 20 handwritten queries. Every case requires an expected-term hit
and complete citation metadata; a failing case makes the evaluation fail. The runner compares the
current result with the committed baseline and writes a separate ignored report, so a failed run
cannot overwrite the baseline. M7 aggregates cards by niche and month and classifies each requested
niche as rising, flat, saturated, or gap using explicit deterministic thresholds. Trend reports
include snapshot hash, date coverage, tag coverage, source counts, and the full monthly series.

The retrieval service loads the shared corpus snapshot from `CORPUS_INPUT_PATH` and exposes
`POST /search` with bounded query, top-k, source, niche, date, and retrieval-version fields. Each
result returns the evidence ID, card ID, source, URL, scores, publication date, and niche tags.
`GET /index/status` reports safe index counts; missing or invalid snapshots make search return
503 instead of guessing or returning ungrounded results.
