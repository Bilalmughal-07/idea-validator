# AI Usage Log

This log is updated for every meaningful AI-assisted contribution. It records what was requested,
what the members changed, and why.

On 2026-12-02, Codex diagnosed and fixed the M6 hashed-vector collision found in a live browser
check. Codex ran the API regression, retrieval gate, and before/after browser check. Member review
is pending. The fix prevents an unrelated source from being counted as decision evidence.

On 2026-12-02, Codex implemented the review fixes for verdict sensitivity, stored workflow state,
and deployed runtime boundaries. Codex reproduced the duplicate-gate failures and exercised shared
PostgreSQL approval state with two local gateway and orchestration processes. Member re-review is
pending.

| Date | Tool | What was requested | What was changed/verified by members | Why |
|---|---|---|---|---|
| 2026-12-01 | Codex | Read the master prompt and both authoritative PDFs; establish requirements and harness | Requirements, plans, matrix and harness drafted; PDF pages rendered and visually inspected; GitHub empty state verified | Create a persistent, evidence-based baseline before implementation |
