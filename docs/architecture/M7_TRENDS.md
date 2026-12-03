# M7 trend report

Collected cards with source-provided niche tags keep those tags. Cards without tags receive bounded,
explainable tags from `services/collection/src/tagging.py`; the tags are inferred metadata, not
source-authored claims. The report command rebuilds `CardRecord` values from JSONL and runs the
deterministic monthly `TrendAnalyzer`:

```text
python -m scripts.build_trend_report data/local/corpus/cards.jsonl \
  --start-month 2026-01 --months 12 \
  --output data/local/corpus/trend-report.json
```

The output contains source/niche counts and rising, flat, saturated, or gap classifications. It is
analytics evidence for the corpus, not a substitute for the Discover/Validate UI or verdict engine.
