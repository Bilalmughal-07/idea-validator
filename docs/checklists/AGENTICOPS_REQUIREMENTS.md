# AgenticOps Requirements

- [ ] Every step/tool/model call has run ID, parent, kind, input/output, tokens, cost, latency, retries, model, cache and error.
- [ ] Budgets cap tokens, pages, steps and cost; over-budget pauses or stops.
- [ ] Prompt/rubric versions are recorded with verdicts and changes trigger evaluation.
- [ ] Stored runs can be replayed using recorded tool results.
- [ ] Evaluation harness reports verdict agreement/confusion plus tool/evidence/budget/injection behavior.
- [ ] Ingestion produces freshness, niche coverage and verdict-distribution drift reports.
- [ ] Dashboard/metrics show cost, latency, cache hits, fallbacks, approvals and blocked injections.
