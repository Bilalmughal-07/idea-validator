# Verification Matrix

Statuses distinguish implementation from final acceptance evidence. `Implemented` means the code and
relevant local/hosted checks exist; it does not claim that a live external system has been verified.

| Area | Planned verification | Evidence location | Current status |
|---|---|---|---|
| Requirements | Review every row against both PDFs and record owner, acceptance and evidence | `docs/requirements/TRACEABILITY_MATRIX.md`, `docs/checklists/` | In progress; checklist reconciliation is active |
| Auth/profile | Clean-checkout API, integration, component and runtime tests | `tests/profile/`, profile image evidence, merged Hanan core PRs | Implemented; final clean-environment/runtime evidence pending |
| Collection/policy/ingestion | Connector fixtures, policy, dedup/chunk, provenance and repeat-run checks | `tests/collection/`, `docs/data/`, `docs/evidence/CORPUS_AUDIT_2026-12-01.json` | Implemented with local evidence; fresh reproducibility and live policy evidence pending |
| Verdict | Unit, boundary, reproducibility, worked-example and what-if checks | `tests/verdict/`, verdict evidence, merged Hanan PRs | Implemented and CI-tested; final acceptance matrix evidence pending |
| Data collection | Three-source collection, rate/backoff/security tests and reproducible snapshot | `tests/collection/`, `docs/data/SOURCE_POLICY.md`, corpus audit | 1,500-card/three-source evidence exists; repeat/live evidence pending |
| RAG | 20-query retrieval evaluation, citations, filters, reranking and regression baseline | `eval/retrieval/`, `tests/retrieval/`, retrieval evidence | Implemented; 20-query gate recorded; current-dev rerun and final evidence pending |
| Trends | Niche/time-series classification and gap outputs | `services/retrieval/src/trends.py`, trend evidence | Implemented; final integrated-runtime evidence pending |
| Agents/guardrails | Bounded debate, replay, claim checks, input rails, approval and challenge tests | `tests/agents/`, `tests/guardrails/`, service evidence | Implemented with local/container checks; integrated runtime and injection evidence pending |
| Fine-tuning | Dataset audit, training logs, served scorer and three-model comparison | `jobs/finetune/`, `eval/results/` | Pending |
| Agent evaluation | Replay, invalid JSON, timeout, empty source, poisoned page, drift and dashboard evidence | `tests/agents/`, `traces/`, evaluation artifacts | Partial implementation; full behavior/drift/nightly evidence pending |
| CI/CD | PR checks, image scans, Jenkins green/failing runs, registry, staging, nightly and promotion stop | `.github/`, `Jenkinsfile`, `scripts/verify_delivery.py`, delivery evidence | PR CI and structural checks exist; live Jenkins/registry/staging/nightly evidence pending; Actions quota exhausted |
| Docker | Pinned, multi-stage, non-root, SHA-tagged images with critical-scan failure behavior | Dockerfiles, `.dockerignore`, CI runs | Implemented and repeatedly built; final complete image audit pending |
| Kubernetes | Deployments, stateful storage, probes, resources, HPA, Jobs/CronJobs, rollout/rollback | `k8s/`, network/rollout verifiers, cluster evidence | Static/manifests evidence exists; live CNI, metrics-server, rollout and rollback pending |
| Scheduled operations | Collection/evaluation CronJobs, PVC artifact paths and failure handling | `k8s/jobs.yaml`, `k8s/data.yaml`, scheduled-operations evidence | Manifests and smoke checks exist; live scheduled execution pending |
| GitHub workflow | Issues, branches, authorship, opposite-member review, conflict, protected branches | GitHub history, issue #108, PR #109, `docs/evidence/` | Implementation stack merged; PR #109 documents remaining work; branch protection remains blocked by plan |
| Submission | Report, screenshots, ADRs, AI log, contribution table and final audit | `docs/`, `harness/`, submission materials | Pending; contribution hours, roll numbers and signatures are not confirmed |
