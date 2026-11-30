# Dependency Map

```text
M2 profile/session/cache ─┐
                         ├─> M3 orchestrator ──> M1 live API/UI
M5 tool layer ──> M4 scouts ──> M6i ingestion ──> M6 RAG ──> M7 niches/trends
                                      │             │            ├─> M8 ideator/gap/skeptic
                                      │             └────────────┴─> M9 scorers ──> M10 model
                                      │                                      │
                                      └─> evidence contracts ────────────────┴─> M11 verdict
M12 guardrails/approvals ────────────────────────> M3, M8, M9, M11, M1
M13 traces/budgets/evaluation ───────────────────> every agent and M1
M14 CI/CD/Kubernetes ───────────────────────────> every deployable module
```

## Safe parallelism

- M11 contracts/tests can proceed in parallel with M1/M2 schema work.
- M5 connector policy can proceed in parallel with M11 once shared schemas are frozen.
- M14 CI skeleton can proceed while application modules are developed.
- M7 analysis can start after the first stable card schema, but final results depend on M6i minimums.

## Shared-contract freezes

Freeze profile, idea card, evidence item, dimension score, verdict and trace schemas before wiring
agents. Changes require a version bump, migration note, contract tests and an ADR.
