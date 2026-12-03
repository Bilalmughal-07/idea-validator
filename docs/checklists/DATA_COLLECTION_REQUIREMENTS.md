# Data Collection Requirements

- [ ] Select at least three permitted public platforms and document API/terms/robots decisions.
- [ ] M5 has a domain allow-list, clear User-Agent, per-domain rate limits, cache, retries/backoff and timeouts.
- [ ] No login/private data is collected; only needed public card fields are retained.
- [ ] Raw/fetched text is sanitized and model-directed instructions are treated as data.
- [ ] Source, public URL, publication date and fetch date are stored for every card and validated by the corpus audit.
- [ ] CronJobs and on-demand collection have failure handling and metrics.
- [ ] A deterministic snapshot and hash-bound manifest make ingestion/replay independent of source availability.
