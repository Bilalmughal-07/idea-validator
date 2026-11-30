# Verification Matrix

| Area | Planned verification | Evidence location | Status |
|---|---|---|---|
| Requirements | Matrix row review against both PDFs | `docs/requirements/TRACEABILITY_MATRIX.md` | In progress |
| Auth/profile | API/integration/component tests | `tests/profile/`, profile image smoke logs, screenshots | Implemented but unverified |
| Collection/policy/ingestion | Connector fixtures, policy tests, dedup/chunk tests | `tests/collection/`, collection image smoke logs | Implemented but unverified |
| Verdict | Unit, boundary, reproducibility, worked example | `tests/verdict/`, verdict image smoke logs | Implemented but unverified |
| Data collection | Connector fixtures, rate/backoff/security tests, snapshots | `tests/scouts/`, `data/` | Pending |
| RAG | 20-query retrieval evaluation and regression gate | `eval/retrieval/`, `tests/retrieval/`, retrieval image smoke logs | Implemented but unverified |
| Trends | Niche/month time series and classification tests | `services/retrieval/src/trends.py`, `tests/retrieval/test_trends.py` | Implemented but unverified |
| Agents/guardrails | Bounded debate, claim checks, input rails, approval gate | `tests/agents/`, `tests/guardrails/`, service image smoke logs | Implemented but unverified |
| Fine-tuning | Dataset audit, training logs, three-model comparison | `jobs/finetune/`, `eval/results/` | Pending |
| Agents | Replay/behaviour tests and traces | `tests/agents/`, `traces/` | Pending |
| CI/CD | PR checks, Jenkins green/failing runs | `.github/`, `Jenkinsfile`, screenshots | Implemented but unverified |
| Kubernetes | Apply, probes, resources, network denial/allow, rollout/rollback | `k8s/`, `docs/screenshots/` | Implemented but unverified |
| Submission | Report, screenshots, decisions, AI log, contribution table | `docs/submission/` | Pending |
