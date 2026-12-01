# Executable Task Backlog

Each task maps to one or more traceability IDs. Owners and reviewers must be confirmed in GitHub
before the first pull request. Status starts at `Pending` and may not become `Verified` from code
existence alone.

| Task | Title | Owner | Reviewer | Branch | Depends on | Acceptance | Status |
|---|---|---|---|---|---|---|---|
| BASE-001 | Add baseline docs, harness and checklists | Hanan | Bilal | docs/hanan/requirements-harness | none | Docs render, JSON parses, status recorded | In progress |
| BASE-002 | Add repo remote, branch strategy and PR templates | Bilal | Hanan | ci/bilal/repository-foundation | BASE-001 | Remote, templates and workflow documented | Pending |
| BASE-003 | Protect main and configure required checks | Bilal | Hanan | workflow-github-state | BASE-002 | Settings screenshot and API readback | Blocked by GitHub plan |
| CONTRACT-001 | Define shared JSON/Pydantic schemas | Hanan | Bilal | feat/hanan/shared-contracts | BASE-001 | All guide examples validate; contract tests | In progress |
| CONTRACT-002 | Define OpenAPI and internal service contracts | Hanan | Bilal | feat/hanan/api-contracts | CONTRACT-001 | Endpoints and error shapes documented | In progress |
| M11-001 | Implement score/dimension/config types | Hanan | Bilal | feat/hanan/m11-types | CONTRACT-001 | Input validation and versioned config | Implemented but unverified |
| M11-002 | Implement deterministic gates and verdict mapping | Hanan | Bilal | feat/hanan/m11-verdict | M11-001 | Every gate/threshold boundary tested | Implemented but unverified |
| M11-003 | Implement confidence, sensitivity, challenge and what-if | Hanan | Bilal | feat/hanan/m11-stability | M11-002 | Worked example and reproducibility pass | Implemented but unverified |
| M1M2-001 | Create gateway/profile service skeleton | Hanan | Bilal | feat/hanan/core-service-skeleton | CONTRACT-002 | Health/readiness and config tests | Implemented but unverified |
| M1M2-002 | Implement auth, profile and migrations | Hanan | Bilal | feat/hanan/auth-profile | M1M2-001 | Register/login/profile integration pass | Implemented but unverified |
| M1M2-003 | Implement Redis cache keys/invalidation/history | Hanan | Bilal | feat/hanan/cache-history | M1M2-002 | Profile/rubric-aware cache tests | Implemented but unverified |
| M5-001 | Implement allow-list, rate limit, robots and sanitizer | Bilal | Hanan | feat/bilal/m5-tool-policy | CONTRACT-001 | Security/poisoned-text tests | Implemented but unverified |
| M4-001 | Implement Hacker News connector via official API | Bilal | Hanan | feat/bilal/m4-hackernews-scout | M5-001 | Fixture, retry and provenance tests | Implemented but unverified |
| M4-002 | Add GitHub and third permitted source connectors | Bilal | Hanan | feat/bilal/m4-source-connectors | M4-001 | Three-source collection contract | Implemented but unverified |
| M6I-001 | Implement idempotent card ingestion/dedup/chunking | Bilal | Hanan | feat/bilal/m6i-ingestion | M4-002 | Repeat run creates no duplicates | Implemented but unverified |
| M6-001 | Implement keyword/semantic/hybrid retrieval | Bilal | Hanan | feat/bilal/m6-hybrid-search | M6I-001 | Evidence IDs and filters returned | Implemented but unverified |
| M6-002 | Build 20-query retrieval evaluation/gate | Bilal | Hanan | test/bilal/rag-evaluation | M6-001 | Baseline and failing regression case | Implemented but unverified |
| M7-001 | Implement niche clustering and time series | Bilal | Hanan | feat/bilal/m7-trend-analysis | M6-001 | Rising/flat/saturated/gaps tests | Implemented but unverified |
| M8-001 | Implement ideator/gap analyst/skeptic loop | Bilal | Hanan | feat/bilal/m8-ideation-agents | M6-001,M7-001,M5-001 | Bounded evidence-backed debate replay | Implemented but unverified |
| M9-001 | Implement four scorer rubrics and schema | Hanan | Bilal | phase-3-m2-implementation | CONTRACT-001,M6-001 | Parallel scores cite evidence or abstain | Implemented but unverified |
| M10-001 | Build >=300-example dataset with >=60 checks | Hanan | Bilal | phase-3-m2-implementation | M6-001,M9-001 | Split by idea and audit report | In progress |
| M10-002 | Train/serve LoRA or QLoRA 1B-3B scorer | Hanan | Bilal | feat/hanan/m10-lora-scorer | M10-001 | Container /score, /health, /ready | Pending |
| M10-003 | Compare base/fine-tuned/hosted models | Hanan | Bilal | eval/hanan/model-comparison | M10-002 | Required metrics and non-help example | Pending |
| M12-001 | Implement claim checking and input rails | Bilal | Hanan | feat/bilal/m12-guardrails | M5-001,M6-001 | Injection and unsupported-claim tests | Implemented but unverified |
| M3-001 | Implement Discover/Validate state machines | Hanan | Bilal | phase-3-m2-implementation | M1M2-002,M11-002,M12-001 | Retries/timeouts/budget stop traced | Implemented but unverified |
| M13-001 | Implement trace, budget, replay and metrics | Hanan | Bilal | phase-3-m2-implementation | M3-001 | JSONL traces/replay/metrics tests | Implemented but unverified |
| E2E-001 | Wire Discover workflow and live UI | Hanan | Bilal | feat/hanan/discover-workflow | M3-001,M8-001 | U2/U3/U4/U9 evidence | Pending |
| E2E-002 | Wire Validate/challenge/what-if workflow | Hanan | Bilal | feat/hanan/validate-workflow | M3-001,M9-001,M11-003,M12-001 | U5-U10 evidence | Pending |
| PLATFORM-001 | Add Dockerfiles/Compose and image scanning | Bilal | Hanan | build/bilal/container-foundation | CONTRACT-002 | Pinned, non-root, SHA tags | Implemented but unverified |
| PLATFORM-002 | Add GitHub Actions PR pipeline | Bilal | Hanan | ci/bilal/github-actions | PLATFORM-001 | Required checks and failure gate | Implemented but unverified |
| PLATFORM-003 | Add Kubernetes manifests and probes | Bilal | Hanan | devops/bilal/kubernetes | PLATFORM-001 | Apply/health/limits/autoscale | Implemented but unverified |
| PLATFORM-004 | Add NetworkPolicy and prove denial/allow | Bilal | Hanan | devops/bilal/network-policy | PLATFORM-003 | Non-M5 denied; M5 allowed | Implemented but unverified |
| PLATFORM-005 | Add Jenkins delivery/nightly/rollback | Bilal | Hanan | ci/bilal/jenkins-delivery | PLATFORM-003 | Green/failing/rollback evidence | Implemented but unverified |
| PLATFORM-006 | Add Kubernetes autoscaler and rollout policy | Bilal | Hanan | devops/bilal/k8s-ops | PLATFORM-003 | HPA/rollout/undo evidence | Implemented but unverified |
| PLATFORM-007 | Add Kubernetes smoke and evidence collection | Bilal | Hanan | devops/bilal/k8s-ops | PLATFORM-004 | Manifest/live evidence report | Implemented but unverified |
| DATA-003 | Add reproducible public-source corpus collector | Bilal | Hanan | data/bilal/corpus-collector | M4,M5,M6 | Versioned JSONL snapshot | Implemented but unverified |
| DATA-004 | Add corpus provenance and quality audit | Bilal | Hanan | data/bilal/corpus-collector | DATA-003 | 1,500-card/3-source audit report | Implemented but unverified |
| RAG-003 | Build keyword and sparse embedding indexes | Bilal | Hanan | rag/bilal/retrieval-index | M6-001 | Index stats and hybrid citations | Implemented but unverified |
| RAG-004 | Add repeatable retrieval index manifest | Bilal | Hanan | rag/bilal/retrieval-index | RAG-003 | Rebuild manifest and evidence | Implemented but unverified |
| PLATFORM-008 | Add Kubernetes scheduled collection and evaluation jobs | Bilal | Hanan | devops/bilal/scheduled-jobs | PLATFORM-006,DATA-003 | CronJob success/failure evidence | Implemented but unverified |
| PLATFORM-009 | Persist corpus and evaluation artifacts on Kubernetes storage | Bilal | Hanan | devops/bilal/scheduled-jobs | PLATFORM-008 | PVC-backed artifact evidence | Implemented but unverified |
| DATA-005 | Document public API terms and robots decisions | Bilal | Hanan | data/bilal/source-policy | M5 | Policy record and tests | Implemented but unverified |
| DATA-006 | Add machine-readable collection run metrics | Bilal | Hanan | data/bilal/source-policy | DATA-003 | Run metrics artifact | Implemented but unverified |
| RAG-005 | Add deterministic niche tagging | Bilal | Hanan | rag/bilal/trend-report | M6-001 | Tag coverage and fallback tests | Implemented but unverified |
| RAG-006 | Build corpus-backed M7 trend report | Bilal | Hanan | rag/bilal/trend-report | RAG-005 | Monthly trend evidence | Implemented but unverified |
| EVAL-001 | Build human-labelled verdict set and matrices | Hanan | Bilal | eval/hanan/verdict-labels | M11-003 | Before/after confusion matrices | Pending |
| EVAL-002 | Add agent behaviour/drift evaluation job | Hanan | Bilal | eval/hanan/agent-evaluation | M13-001 | Required behaviour cases/nightly job | Pending |
| FINAL-001 | Capture evidence and final audit | Bilal/Hanan | each other | docs/shared/final-audit | all prior | Report, screenshots, logs, signed table | Pending |
