# Public-source corpus workflow

The collector uses only the allow-listed Hacker News, GitHub, and Dev.to connectors. It writes a
JSONL snapshot to the ignored `data/local/corpus/` directory, preserving source, external ID,
canonical URL, publication/fetch timestamps, sanitized text, and a deterministic card ID.

Run a bounded collection and then audit the result:

```text
python -m scripts.collect_corpus --target 1500 --output data/local/corpus/cards.jsonl --metrics-output data/local/corpus/metrics.json
python -m scripts.audit_corpus data/local/corpus/cards.jsonl --manifest data/local/corpus/cards.manifest.json --report data/local/corpus/audit.json
```

Use `--allow-partial` only while developing or when recording a partial-source failure. The default
audit is a hard gate at 1,500 cards, three sources, complete publication/fetch dates, sanitized
text, and a manifest bound to the exact snapshot hash and source inventory. A passing unit test or
manifest is not live corpus evidence; the final submission must retain the generated audit report
and source snapshot metadata from an actual collection run.

The collector sorts records deterministically, writes a secret-free manifest beside the snapshot,
retries transient connector failures with bounded exponential backoff, applies the configured host
interval and timeouts, deduplicates canonical URLs, and never stores credentials. It does not
bypass robots, terms, or the connector host allow-list.
