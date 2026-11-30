# Kubernetes Requirements

- [ ] Namespace `idea-validator` exists and all workloads are scoped to it.
- [ ] Deployments/Services cover M1, M3, M5-M13 as documented.
- [ ] Postgres, Redis and vector store use stateful/PVC-backed deployment as appropriate.
- [ ] CronJobs run scouts and ingestion/freshness; Job runs evaluation.
- [ ] ConfigMaps hold weights, thresholds, floors, budgets and rubric versions; Secrets hold keys/passwords.
- [ ] Every workload has liveness/readiness, requests/limits, non-root and pinned image settings.
- [ ] API gateway has autoscaling.
- [ ] Ingress is the single entry point and UI reaches API only.
- [ ] RollingUpdate has `maxUnavailable: 0`; rollout and rollback are demonstrated.
