# Phase Plan

## Phase 0 - Requirements and harness

Owner: Hanan (analysis/state) and Bilal (repository/platform)

- Verify source PDFs, page counts and extracted requirements.
- Create traceability matrix, acceptance criteria and checklist index.
- Create repository instructions, state files, failure log and session handoff.
- Create initial issue/branch/PR templates and AI-usage log.
- Exit: all mandatory IDs have an owner, phase, dependency, acceptance and verification method.

## Phase 1 - Foundations

- Add shared Pydantic/JSON schemas for profiles, cards, evidence, scores, verdicts and traces.
- Add FastAPI service template with `/health` and `/ready`, structured logging and config loading.
- Add Postgres/Redis/vector-store Compose services and migration tooling.
- Add GitHub Actions PR checks, Docker build/scan and manifest validation.
- Add K8s namespace, ConfigMaps/Secrets templates, ingress and a minimal health deployment.
- Exit: a new checkout can run the documented doctor/setup commands and CI validates the skeleton.

## Phase 2 - Application core

- Implement M1 gateway/UI shell, auth, profile and rate limiting.
- Implement M2 repositories, migrations, cache keys, invalidation and run/history persistence.
- Add API contract tests and component tests.
- Exit: U1, profile-aware cache behavior and health/readiness are verified.

## Phase 3 - Verdict engine

- Implement dimension score validation, gates, weights, thresholds, confidence and verdict mapping.
- Implement sensitivity, stability, challenge adjustment and what-if search.
- Reproduce the 70.5 worked example and edge cases exactly enough to document any rounding choice.
- Exit: M11 has no model/network dependency and the full deterministic suite passes.

## Phase 4-7 - Data, RAG and AI

- Implement M5 policy and connector abstraction; add HN/GitHub plus a third permitted source.
- Implement M4 scheduled/on-demand scouts and M6i idempotent ingestion.
- Implement M6 hybrid retrieval/reranking/evaluation and M7 trend analysis.
- Implement M8 debate, M9 four scorers, M10 model interface/training/evaluation and M12 guardrails.
- Exit: data minimums, evidence traceability, scorer schemas and model comparison are measured.

## Phase 8-10 - Product, Ops and evaluation

- Implement M3 state machines and live events; wire Discover and Validate.
- Implement M13 traces/budgets/replay/metrics/drift/dashboard.
- Implement M14 Jenkins/K8s rollout/rollback/NetworkPolicy and required evidence capture.
- Build the human-labelled set, tune thresholds and produce confusion matrices.
- Exit: U1-U10, operational checks and evaluation artifacts are complete or have documented blockers.

## Phase 11 - Submission audit

- Run the requirement matrix and definition-of-done audit.
- Capture only genuine screenshots and redact secrets.
- Generate <=10-page report plus screenshots, contribution table and AI log.
- Exit: no mandatory item is marked verified without evidence; remaining blockers are explicit.
