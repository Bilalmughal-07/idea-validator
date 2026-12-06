# Idea Generator with Go / No-Go

CS4032 Software Construction and Development semester project for FAST-NUCES.

This repository contains an evidence-backed, multi-agent system that helps students discover
and validate project ideas. The final verdict is computed by a deterministic, unit-tested verdict
engine; models provide rubric-constrained scores and evidence, not the verdict.

## Current status

The application runs in Docker Compose for development and in kind with Calico for staging.
The reports under `docs/evidence/` identify the revision, environment and results of each run.
See:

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

## Start locally

Install Docker Desktop with Compose, Python 3.12, and Git. From the repository root:

```sh
python -m venv .venv
# Activate .venv for your shell, then install the development dependencies.
python -m pip install -r requirements-dev.txt
docker compose up --build --wait
```

Open [the local application](http://127.0.0.1:8000/ui/). Create an account and save a profile.
Use Discover with a niche, or enter an idea in Validate. Set private credentials through your
environment or a local `.env` based on `.env.example`; keep it outside Git.

The default Compose setup uses the starter fixture. To reproduce the public corpus evaluation,
follow the [corpus acceptance instructions](docs/evidence/CORPUS_RETRIEVAL_ACCEPTANCE_2026-12-06.md)
and run `python -m scripts.evaluate_retrieval --input data/local/corpus/cards.jsonl`.
Treat the snapshot and its manifest as a pair and verify them with `scripts.audit_corpus`.

For development checks, run `make lint typecheck test verify` and `npm ci && npm run check:web`.
For staging delivery, rollback, and local Jenkins setup, see the
[staging runbook](docs/architecture/STAGING_RUNBOOK.md). For model training and comparison, see the
[M10 dataset guide](docs/architecture/M10_DATASET_GATE.md).
