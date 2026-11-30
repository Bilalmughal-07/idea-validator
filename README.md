# Idea Generator with Go / No-Go

CS4032 Software Construction and Development semester project for FAST-NUCES.

This repository will contain an evidence-backed, multi-agent system that helps students discover
and validate project ideas. The final verdict is computed by a deterministic, unit-tested verdict
engine; models provide rubric-constrained scores and evidence, not the verdict.

## Current status

The GitHub repository was empty when this baseline was prepared. Requirements analysis and the
engineering harness are being established first. See:

- `docs/requirements/REQUIREMENTS_ANALYSIS.md`
- `docs/requirements/TRACEABILITY_MATRIX.md`
- `docs/planning/MASTER_PLAN.md`
- `harness/PROJECT_STATE.json`

No feature is marked verified until its implementation and evidence exist.

## Scope at a glance

- Discover and Validate workflows with live progress and approval gates.
- Profile-aware recommendations and history.
- Public-source collection through a controlled tool layer.
- At least 1,500 deduplicated idea cards from at least three sources.
- Hybrid RAG search with evidence citations and retrieval evaluation.
- Four parallel validation scorers using versioned rubrics.
- Fine-tuned 1B-3B scoring model with base/fine-tuned/hosted comparison.
- Deterministic M11 verdict engine with gates, thresholds, stability and what-if analysis.
- Guardrails, AgenticOps, CI/CD, Docker and Kubernetes deployment.

## Local commands

The commands are introduced incrementally and must remain executable as the system grows:

```text
make doctor
make setup
make lint
make typecheck
make test
make verify
```

See `harness/INSTRUCTIONS.md` for the current environment contract and blockers.
