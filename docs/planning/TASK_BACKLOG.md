# Executable Task Backlog

Each task maps to one or more traceability IDs. Owners and reviewers must be confirmed in GitHub
before the first pull request. Status starts at `Pending` and may not become `Verified` from code
existence alone.

| Task | Title | Owner | Reviewer | Branch | Depends on | Acceptance | Status |
|---|---|---|---|---|---|---|---|
| BASE-001 | Add baseline docs, harness and checklists | Hanan | Bilal | docs/hanan/requirements-harness | none | Docs render, JSON parses, status recorded | In progress |
| BASE-002 | Add repo remote, branch strategy and PR templates | Bilal | Hanan | ci/bilal/repository-foundation | BASE-001 | Remote, templates and workflow documented | Pending |
| BASE-003 | Protect main and configure required checks | Bilal | Hanan | workflow-github-state | BASE-002 | Settings screenshot and API readback | Blocked by GitHub plan |
| CONTRACT-001 | Define shared JSON/Pydantic schemas | Hanan | Bilal | feat/hanan/shared-contracts | BASE-001 | All guide examples validate; contract tests | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| CONTRACT-002 | Define OpenAPI and internal service contracts | Hanan | Bilal | feat/hanan/api-contracts | CONTRACT-001 | Endpoints and error shapes documented | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M11-001 | Implement score/dimension/config types | Hanan | Bilal | feat/hanan/m11-types | CONTRACT-001 | Input validation and versioned config | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M11-002 | Implement deterministic gates and verdict mapping | Hanan | Bilal | feat/hanan/m11-verdict | M11-001 | Every gate/threshold boundary tested | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M11-003 | Implement confidence, sensitivity, challenge and what-if | Hanan | Bilal | feat/hanan/m11-stability | M11-002 | Worked example and reproducibility pass | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M1M2-001 | Create gateway/profile service skeleton | Hanan | Bilal | feat/hanan/core-service-skeleton | CONTRACT-002 | Health/readiness and config tests | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M1M2-002 | Implement auth, profile and migrations | Hanan | Bilal | feat/hanan/auth-profile | M1M2-001 | Register/login/profile integration pass | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M1M2-003 | Implement Redis cache keys/invalidation/history | Hanan | Bilal | feat/hanan/cache-history | M1M2-002 | Profile/rubric-aware cache tests | Verified locally; see `docs/evidence/HANAN_CORE_ACCEPTANCE_2026-12-05.md` |
| M5-001 | Implement allow-list, rate limit, robots and sanitizer | Bilal | Hanan | feat/bilal/m5-tool-policy | CONTRACT-001 | Security/poisoned-text tests | Implemented but unverified |
| M4-001 | Implement Hacker News connector via official API | Bilal | Hanan | feat/bilal/m4-hackernews-scout | M5-001 | Fixture, retry and provenance tests | Implemented but unverified |
| M4-002 | Add GitHub and third permitted source connectors | Bilal | Hanan | feat/bilal/m4-source-connectors | M4-001 | Three-source collection contract | Implemented but unverified |
| M6I-001 | Implement idempotent card ingestion/dedup/chunking | Bilal | Hanan | feat/bilal/m6i-ingestion | M4-002 | Repeat run creates no duplicates | Implemented but unverified |
| M6-001 | Implement keyword/semantic/hybrid retrieval | Bilal | Hanan | feat/bilal/m6-hybrid-search | M6I-001 | Evidence IDs and filters returned | Implemented but unverified |
| M6-002 | Build 20-query retrieval evaluation/gate | Bilal | Hanan | test/bilal/rag-evaluation | M6-001 | Baseline and failing regression case | Implemented but unverified |
| M7-001 | Implement niche clustering and time series | Bilal | Hanan | feat/bilal/m7-trend-analysis | M6-001 | Rising/flat/saturated/gaps tests | Implemented but unverified |
| M8-001 | Implement ideator/gap analyst/skeptic loop | Bilal | Hanan | feat/bilal/m8-ideation-agents | M6-001,M7-001,M5-001 | Bounded evidence-backed debate replay | Implemented but unverified |
| M9-001 | Implement four scorer rubrics and schema | Hanan | Bilal | feat/hanan/m9-validation-scorers | CONTRACT-001,M6-001 | Parallel scores cite evidence or abstain | Implemented; integrated evidence pending |
| M10-001 | Build >=300-example dataset with >=60 checks | Hanan | Bilal | feat/hanan/m10-training-data | M6-001,M9-001 | Split by idea and audit report | Verified locally: 300 examples, 60 Bilal-reviewed held-out rows, 10 per dimension |
| M10-002 | Train/serve LoRA or QLoRA 1B-3B scorer | Hanan | Bilal | feat/hanan/m10-lora-scorer | M10-001 | Container /score, /health, /ready | QLoRA training completed on CUDA; adapter and manifest recorded; hosted runtime mount remains pending |
| M10-003 | Compare base/fine-tuned/hosted models | Hanan | Bilal | eval/hanan/model-comparison | M10-002 | Required metrics and non-help example | Base and fine-tuned rows executed; hosted rows and non-help case remain pending |
| M12-001 | Implement claim checking and input rails | Bilal | Hanan | feat/bilal/m12-guardrails | M5-001,M6-001 | Injection and unsupported-claim tests | Implemented but unverified |
| M3-001 | Implement Discover/Validate state machines | Hanan | Bilal | feat/hanan/m3-orchestrator | M1M2-002,M11-002,M12-001 | Retries/timeouts/budget stop traced | Implemented; integrated runtime evidence pending |
| M13-001 | Implement trace, budget, replay and metrics | Hanan | Bilal | feat/hanan/m13-agentops | M3-001 | JSONL traces/replay/metrics tests | Implemented; persistent/runtime evidence pending |
| E2E-001 | Wire Discover workflow and live UI | Hanan | Bilal | feat/hanan/discover-workflow | M3-001,M8-001 | U2/U3/U4/U9 evidence | Implemented; UI/runtime evidence pending |
| E2E-002 | Wire Validate/challenge/what-if workflow | Hanan | Bilal | feat/hanan/validate-workflow | M3-001,M9-001,M11-003,M12-001 | U5-U10 evidence | Implemented; UI/runtime evidence pending |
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
| EVAL-001 | Build human-labelled verdict set and matrices | Hanan | Bilal | eval/hanan/verdict-labels | M11-003 | Before/after confusion matrices | Implementation complete; human labels pending |
| EVAL-002 | Add agent behaviour/drift evaluation job | Hanan | Bilal | eval/hanan/agent-evaluation | M13-001 | Required behaviour cases/nightly job | Deterministic timeout/budget/drift checks passed locally; scheduled/runtime evidence pending |
| FINAL-001 | Capture evidence and final audit | Bilal/Hanan | each other | docs/shared/final-audit | all prior | Report, screenshots, logs, signed table | Pending |

## Bilal remaining-work plan

These tasks cover the remaining Bilal-owned verification, remediation, platform, and evidence work. They do not duplicate implementation already merged into `dev`. Each task should use one issue, one focused branch, one linked PR, local verification, and recorded evidence before it is marked `Verified`.

| Task | Requirement links | Focused branch | Depends on | Definition of done | Status |
|---|---|---|---|---|---|
| BILAL-01 | BASE-002, DOC-001 | `docs/bilal/progress-reconciliation` | Current `dev` | Reconcile backlog, progress, verification matrix, state, handoff, and contribution records with the current merged repository; remove stale PR claims and leave unresolved items explicitly pending. | Committed locally in this branch |
| BILAL-02 | CI-001, PLATFORM-002 | `ci/bilal/actions-quota-recovery` | Actions billing/reset decision | Obtain an Actions run with all mandatory jobs; record the quota blocker or budget decision; rerun only failed jobs and preserve a genuine failure log. | Local safeguards committed; hosted verification blocked by exhausted quota |
| BILAL-03 | DATA-003, DATA-004, M6I-001 | `data/bilal/corpus-reproducibility` | M4/M5/M6 code in `dev` | Recollect permitted public data; verify 1,500 unique cards from at least three sources, provenance, dates, stable IDs, sanitization, and a reproducible snapshot manifest without secrets. | Verified locally with a 1,500-card, three-source snapshot and passing hard corpus audit; hosted archival remains pending |
| BILAL-04 | M5-001, DATA-005, DATA-006, SEC-001 | `fix/bilal/source-policy-verification` | BILAL-03 | Verify allow-list, User-Agent, robots/terms decisions, cache, rate limits, retries, timeouts, backoff, metrics, and poisoned-text handling with recorded positive and negative cases. | Verified locally: bounded refresh metrics recorded source failures/retries and the full snapshot passed date, sanitization, provenance, and secret-field checks |
| BILAL-05 | M6-001, M6-002, RAG-003, RAG-004 | `test/bilal/retrieval-quality-evidence` | BILAL-03 | Rebuild indexes, preserve card/evidence IDs, run all 20 handwritten queries, verify filters/reranking/citations, preserve a failing regression case, and confirm the hash-collision guard. | Verified locally: title/summary candidate indexing, coverage-aware top-k, inflection handling, and the refreshed real-corpus gate passed 20/20 |
| BILAL-06 | M7-001, RAG-005, RAG-006 | `test/bilal/trend-report-evidence` | BILAL-05 | Rebuild deterministic niche tags and monthly trend classifications, verify rising/flat/saturated/gap outputs, and document the snapshot-data limitation. | Verified locally against the refreshed hash-bound snapshot with complete date/tag coverage; snapshot analytics limitation remains documented |
| BILAL-07 | M8-001, M12-001, SECURITY-001 | `test/bilal/guardrail-runtime-evidence` | BILAL-04, BILAL-05 | Exercise bounded ideation/debate replay, unsupported claims, prompt injection, budget approvals, claim removal, and evidence-backed adjustments; record server-side enforcement. | Duplicate-evidence, injection, finite-budget, oversized-evidence and challenge paths hardened; local tests pass |
| BILAL-08 | PLATFORM-001, DOCKER-001 | `build/bilal/image-verification` | Current `dev` | Build every deployable image; verify pinned dependencies, multi-stage/non-root images, health/readiness, configurable addresses, commit-SHA tags, and critical-scan failure behavior. | Local Docker Compose built all 11 application images successfully; static contracts pass; Trivy scan remains pending because no local Trivy/hosted runner is available |
| BILAL-09 | PLATFORM-002, CICD-001 | `ci/bilal/github-actions-verification` | BILAL-02, BILAL-08 | Verify PR-triggered lint, type, unit, Verdict Engine, frontend, retrieval, Docker scan, and manifest jobs; preserve one complete green run and one meaningful failing run. | Explicit Verdict/retrieval gates and always-uploaded evidence implemented; hosted green/failing run remains pending Actions quota |
| BILAL-10 | PLATFORM-005, CD-001 | `ci/bilal/jenkins-happy-path` | BILAL-08, live registry/cluster access | Run Jenkins checkout, SHA-tagged build, scan, registry push, staging deploy, smoke test, and artifact archive with credentials kept in Jenkins configuration. | SHA validation, registry-tagged deployment, smoke, rollback and always-archive pipeline implemented; live Jenkins/registry/cluster run pending access |
| BILAL-11 | PLATFORM-005, CD-002 | `test/bilal/jenkins-failure-gates` | BILAL-10 | Force a controlled scan and deployment/smoke failure; prove Jenkins stops promotion and does not leave a failed release active. | Controlled scan/deploy/smoke failure modes and all-service rollback are implemented; hosted failure exercise remains pending Jenkins/cluster access |
| BILAL-12 | PLATFORM-008, PLATFORM-009, EVAL-002 | `devops/bilal/nightly-evaluation` | BILAL-10 | Run scheduled retrieval/evaluation jobs, compare against the stored baseline, persist results on PVC-backed storage, and record successful and failing scheduled behavior. | One-off Job created from the suspended current CronJob passed 20/20 on the PVC-backed snapshot; automatic nightly trigger and Jenkins run remain pending |
| BILAL-13 | PLATFORM-003, PLATFORM-007, PLATFORM-009 | `devops/bilal/kubernetes-runtime-evidence` | BILAL-08, live cluster | Deploy from a clean checkout; verify namespace, workloads, services, stateful storage, probes, resources, ConfigMaps, Secrets, CronJobs, Jobs, logs, and rollout status. | Live local readback passed for workloads, storage, services, scheduled resources, metadata, logs, and rollout; hosted Jenkins evidence remains pending |
| BILAL-14 | PLATFORM-004, K8S-002 | `devops/bilal/networkpolicy-live-proof` | BILAL-13, NetworkPolicy-capable CNI | Prove default-deny egress, DNS/internal access, denied public access from non-M5 workloads, and allowed public HTTPS from M5 only. | Live probe implemented; current kindnet cluster proves internal and collection access but fails non-collection public denial, so a NetworkPolicy-capable CNI is still required |
| BILAL-15 | PLATFORM-006, PLATFORM-007, K8S-003 | `devops/bilal/rollout-rollback-evidence` | BILAL-13, metrics-server | Observe HPA scaling, perform a controlled bad rollout, execute `kubectl rollout undo`, and prove service recovery with logs and screenshots. | Live HPA load evidence passed with scale-out 2→4→5; rollback/undo/smoke passed; hosted Jenkins and screenshots remain pending |
| BILAL-16 | FINAL-001, DOC-001, SCREEN-001 | `docs/bilal/platform-evidence-package` | BILAL-03 through BILAL-15 | Assemble corpus, retrieval, security, CI, Jenkins, registry, Kubernetes, NetworkPolicy, HPA, rollout, rollback, screenshots, known limitations, and contribution evidence for final review. | Acceptance package updated with actual local evidence and explicit CNI, hosted delivery, screenshot, and human-signoff blockers |

### Bilal execution blockers

- GitHub Actions minutes are exhausted; additional hosted verification requires a billing/reset decision.
- Branch protection for private `dev` and `main` is blocked by the current GitHub plan.
- Jenkins, registry, and a NetworkPolicy-capable Kubernetes cluster with metrics-server are required for live evidence.
- No task may be marked verified from static manifests or source code alone when the requirement asks for live runtime proof.
