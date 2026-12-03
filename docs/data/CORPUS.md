# Public-source corpus workflow

The collector uses only the allow-listed Hacker News, GitHub, and Dev.to connectors. It writes a
JSONL snapshot to the ignored `data/local/corpus/` directory, preserving source, external ID,
canonical URL, publication/fetch timestamps, sanitized text, and a deterministic card ID.

Run a bounded collection and then audit the result:

```text
python -m scripts.collect_corpus --target 1500 --output data/local/corpus/cards.jsonl
python -m scripts.audit_corpus data/local/corpus/cards.jsonl --report data/local/corpus/audit.json
```

Use `--allow-partial` only while developing or when recording a partial-source failure. The default
audit is a hard gate at 1,500 cards and three sources. A passing unit test or manifest is not live
corpus evidence; the final submission must retain the generated audit report and source snapshot
metadata from an actual collection run.

The collector retries transient connector failures, applies the configured host interval and
timeouts, deduplicates canonical URLs, and never stores credentials. It does not bypass robots,
terms, or the connector host allow-list.
