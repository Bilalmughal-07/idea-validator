# M3 orchestration and M13 AgenticOps

The orchestration boundary owns the Discover/Validate run lifecycle. A workflow is an ordered
plan of named steps with explicit input keys and dependencies. The runner records lifecycle events,
retries retryable failures a bounded number of times, stops a timed-out step, and pauses before a
step whose estimated cost would exceed the run budget. An approval resumes only the pending work.

When a profile, niche, or other input changes, the runner computes the affected step closure from
input keys and dependencies. Unaffected completed steps are reused and marked `skipped`; changed
steps and their dependants run again. This keeps reruns explainable and avoids repeating expensive
collection or model work.

M13 records typed `TraceRecord` entries with run ID, parent step, kind, input/output, tokens, cost,
latency, retries, model, cache and error fields. `TraceRecorder` enforces step, token, page and cost
budgets before persistence, and `JsonlTraceStore` provides append-only local replay evidence. Replay
returns recorded outputs without invoking a tool or model. `DriftAnalyzer` reports mean evidence
freshness, niche coverage and total-variation verdict-distribution shift against a baseline.

The current slice is independently unit-tested. Gateway wiring, PostgreSQL/Redis persistence,
live UI/SSE evidence, and cluster/runtime evidence remain separate acceptance gates and are not
claimed complete by this module.
