# M4/M5/M6 collection foundation

The collection service keeps public-source access behind a policy boundary. The first connectors
target official public APIs: Hacker News Firebase, GitHub's public API, and Dev.to's public API.
Each connector receives a transport interface, which makes fixture tests deterministic and prevents
tests from depending on live internet state.

M5 policy validates HTTP(S) URLs against an explicit host allow-list, sends a declared User-Agent,
applies a per-host rate limiter, caches successful responses, and sanitizes instruction-like text
before it becomes evidence. The sanitizer does not turn source text into executable instructions.
The deployed network boundary and its Kubernetes verification are described below.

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

## Deployed M5 boundary

Compose and Kubernetes run M4 collection and the M5 tool gateway as separate processes. Both
reuse the scanned collection image. The M5 process exposes fetch and policy endpoints and does
not expose the collection route. M4 and its scheduled Job submit approved source API URLs to M5
through `M5_SERVICE_URL`. M5 validates the host and the supported API path and sanitizes JSON
values before returning data to the connector. It enforces the shared per-host request interval.

Only pods with `app: tool-gateway` receive the public egress rule. The policy keeps its existing
resource name so applying it updates the previous selector in place. Use `verify_network_policy.py`
with an explicit test context and namespace to check both the M4 denial and M5 allowance.
The [Calico test record](../evidence/M5_EGRESS_2026-12-02.md) captures both outcomes.
