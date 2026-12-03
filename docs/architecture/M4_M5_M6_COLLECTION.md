# M4/M5/M6 collection foundation

The collection service keeps public-source access behind a policy boundary. The first connectors
target official public APIs: Hacker News Firebase, GitHub's public API, and Dev.to's public API.
Each connector receives a transport interface, which makes fixture tests deterministic and prevents
tests from depending on live internet state.

M5 policy validates HTTP(S) URLs against an explicit host allow-list, sends a declared User-Agent,
applies a per-host rate limiter, caches successful responses, and sanitizes instruction-like text
before it becomes evidence. The sanitizer does not turn source text into executable instructions.
NetworkPolicy remains a deployment concern and must still be proven in Kubernetes.

M6 normalizes URLs, removes tracking parameters, derives stable card IDs from source and canonical
URL, and stores provenance-preserving chunks. Re-ingesting the same source item is a no-op, so a
repeat run cannot create duplicate cards or chunks. The in-memory store is a test boundary; the
PostgreSQL-backed ingestion repository remains a later integration step.

The collection service exposes a bounded `POST /collect` endpoint for explicitly approved
on-demand runs. The request must carry `approved: true`, limits the target to the verified corpus
minimum, rejects concurrent runs, writes the snapshot to `CORPUS_OUTPUT_PATH`, and returns only
secret-free status and source metrics. `GET /collect/metrics` reports the last run or
`never_run`; it does not expose source payloads or credentials. Scheduled Kubernetes collection
continues to use the dedicated CronJob and shared corpus PVC.

The internal M5 boundary also exposes `POST /fetch` and `GET /fetch/metrics`. Fetch validates the
allow-list before transport access, applies the declared User-Agent, timeout, per-host rate limit,
cache, response-size bound, and untrusted-text sanitizer. Unknown hosts return 403 and transport
is not called; network failures return a generic 502 without exposing response bodies or secrets.
