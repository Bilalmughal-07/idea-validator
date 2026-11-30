# Public source policy

The collector uses official public APIs only. It does not crawl HTML pages, bypass access controls,
collect login/private data, or retain credentials. The policy decision for each connector is:

| Source | Official endpoint | Allowed host | Terms/robots decision | Retained public fields |
| --- | --- | --- | --- | --- |
| Hacker News | Firebase `/v0/topstories.json` and `/v0/item/{id}.json` | `hacker-news.firebaseio.com` | API access is used; no HTML crawl or page scraping | ID, title, public URL, text, publication time |
| GitHub | REST `/search/repositories` | `api.github.com` | Public REST API is used; no authenticated/private repository data | repository ID/name, public HTML URL, description |
| Dev.to | REST `/api/articles` | `dev.to` | Public API is used; no HTML crawl or page scraping | article ID/title/public URL/description/publication time |

Every request sends the declared `idea-validator/0.1` User-Agent, is checked against the host
allow-list, rate-limited per host, cached, retried with bounded backoff, and subject to a timeout.
Untrusted text is sanitized before it becomes evidence. Source, external ID, canonical public URL,
publication time when present, and fetch time are retained for replay/audit. Raw local snapshots are
ignored by Git and must be handled under the course's submission/retention rules.

Collection runs can write a secret-free JSON metrics report with `--metrics-output`; it records
source request/cache/success/failure counts and card deduplication counts, but never response bodies,
tokens, passwords, or private identifiers.

The M5 `POST /fetch` boundary uses the same controls for on-demand reads. `GET /fetch/metrics`
reports only request, cache, network, success, and failure counters; it does not return fetched
content.
