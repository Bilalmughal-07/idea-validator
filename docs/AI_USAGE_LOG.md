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
| 2026-12-02 | Codex | Implement a readable M11 verdict and explain abstention | Codex implemented the card and ran local checks. Member review is pending. | Present U6/U10 scores, decision rationale and public citations in the application |
| 2026-12-02 | Codex | Implement Discover ranking and candidate verdict cards | Codex reproduced retrieval-order ranking, implemented the fix, and ran Python and frontend regression tests. Member review is pending. | Make evidence and the M11 result for each ranked idea accessible |
| 2026-12-02 | Codex | Stream live run activity and approval to the browser | Codex implemented queued starts, event replay and cross-replica stream tests. Member review is pending. | Expose live tools, approval states and spend for U3 |
| 2026-12-02 | Codex | Ask a material question before evaluating a vague idea | Codex implemented and checked the one-question intake and same-run resume in the API and browser. Member review is pending. | Supply missing evidence-query context for U5 |
| 2026-12-02 | Codex | Separate M5 egress from the collection workload | Codex wired both service boundaries, added structural checks and ran a live three-source collection. Member review is pending. | Address the deployment egress evidence requested on Bilal's platform PRs |
| 2026-12-02 | Codex | Deploy the scanned image versions in Jenkins staging | Codex implemented release rendering, rollout verification and rollback, and added regression checks. Member review is pending. | Address the Jenkins and promotion gaps raised in the delivery review |
| 2026-12-03 | Codex | Add a versioned revision from a verdict proposal | Codex implemented persisted revision links, concurrent creation control, a renewed evidence and M11 evaluation, and the version UI. Member review is pending. | Deliver U7 without asserting that a hypothetical improvement is already supported |
| 2026-12-03 | Codex | Add owned idea history and compare two scored ideas | Codex implemented SQL-backed history, owner-gated comparison, a six-dimension browser view, and regression tests. Member review is pending. | Deliver U9 with stored runs and cited evidence for each side |
| 2026-12-03 | Codex | Let users challenge a stored score claim | Codex added per-claim review against stored citations, persisted the defend/remove result, and tested the gateway and browser. Member review is pending. | Deliver U8 while keeping M11 as the only final-verdict authority |
