# Screenshot Checklist

| ID | Required evidence | Expected visible proof | Status |
|---|---|---|---|
| SC-GIT-001 | Protected main | branch settings and required checks | Pending |
| SC-GIT-002 | Required-check PR | PR, review, linked issue and checks | Pending |
| SC-GIT-003 | Intentional conflict | conflict PR and resolution | Pending |
| SC-CI-001 | Green GitHub Actions | successful required checks | Pending |
| SC-CI-002 | Failing GitHub Actions | genuine failed run and stopped gate | Pending |
| SC-CD-001 | Green Jenkins | build/push/deploy/smoke log | Pending |
| SC-CD-002 | Failing Jenkins | failed stage and no promotion | Pending |
| SC-K8S-001 | Pods/workloads | all required pods/workloads running | Pending |
| SC-K8S-002 | Rollout and rollback | rollout status and undo restoration | Pending |
| SC-K8S-003 | NetworkPolicy | non-M5 denied and M5 allowed | Pending |
| SC-APP-001 | Profile/auth | signup/login/profile | Pending |
| SC-APP-002 | Discover | ranked results with live activity | Pending |
| SC-APP-003 | Verdict card | gates/scores/evidence/weights/confidence/stability | Pending |
| SC-APP-004 | Challenge and what-if | accepted/rejected claim and version 2 | Pending |
| SC-APP-005 | Insufficient evidence | missing evidence/no guessing | Pending |
| SC-OPS-001 | Trace | run trace with calls/cost/latency | Pending |
| SC-OPS-002 | Dashboard | cost/latency/cache/fallback/approval/injection metrics | Pending |
| SC-OPS-003 | Drift report | freshness/coverage/verdict distribution shift | Pending |
| SC-RAG-001 | Retrieval result | ranked evidence with IDs and sources | Pending |
| SC-ML-001 | Fine-tuning comparison | base/fine-tuned/hosted metrics table | Pending |

Each captured file must include a caption, requirement ID, date, command/procedure and redacted
secrets. Do not manufacture evidence.
