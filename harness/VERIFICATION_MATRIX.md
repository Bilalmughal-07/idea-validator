# Verification Matrix

| Area | Planned verification | Evidence location | Status |
|---|---|---|---|
| Requirements | Matrix row review against both PDFs | `docs/requirements/TRACEABILITY_MATRIX.md` | In progress |
| Auth/profile | API/integration/component tests | `tests/profile/`, profile image smoke logs, screenshots | Implemented but unverified |
| Collection/policy/ingestion | Connector fixtures, policy tests, dedup/chunk tests | `tests/collection/`, collection image smoke logs, `docs/evidence/CORPUS_AUDIT_2026-12-01.json` | Testing |
| Verdict | Unit, boundary, reproducibility, worked example | `tests/verdict/`, verdict image smoke logs | Implemented but unverified |
| Data collection | Connector fixtures, rate/backoff/security tests, snapshots | `tests/collection/`, `docs/data/SOURCE_POLICY.md`, `docs/evidence/CORPUS_AUDIT_2026-12-01.json`, ignored `data/local/corpus/cards.jsonl` | Testing |
| RAG | 20-query retrieval evaluation and regression gate | `eval/retrieval/`, `tests/retrieval/`, `docs/evidence/RETRIEVAL_INDEX_2026-12-01.json` | Testing |
| Trends | Niche/month time series and classification tests | `services/retrieval/src/trends.py`, `tests/retrieval/test_trends.py` | Implemented but unverified |
| Agents/guardrails | Bounded debate, claim checks, input rails, approval gate | `tests/agents/`, `tests/guardrails/`, service image smoke logs | Implemented but unverified |
| Fine-tuning | Dataset audit, training logs, three-model comparison | `jobs/finetune/`, `eval/results/` | Pending |
| Agents | Replay/behaviour tests and traces | `tests/agents/`, `traces/` | Pending |
| CI/CD | Structural contract verifier plus PR checks and Jenkins green/failing runs | `.github/`, `Jenkinsfile`, `scripts/verify_delivery.py`, `docs/evidence/DELIVERY_CONTRACT_2026-12-01.json`, screenshots | Testing; live runs unverified |
| Kubernetes | Apply, probes, resources, NetworkPolicy scope/denial/allow, HPA, rollout/rollback | `k8s/`, `scripts/verify_network_policy.py`, `scripts/verify_rollout_policy.py`, `docs/evidence/NETWORK_POLICY_2026-12-01.json`, `docs/evidence/ROLLOUT_POLICY_2026-12-01.json`, `docs/screenshots/` | Testing; live CNI/metrics-server/rollout unverified |
| Scheduled operations | Collection/evaluation CronJobs and PVC artifact paths | `k8s/jobs.yaml`, `k8s/data.yaml`, `docs/data/SCHEDULED_OPERATIONS.md` | Implemented but unverified |
| Submission | Report, screenshots, decisions, AI log, contribution table | `docs/submission/` | Pending; protected-main administration readback required |
