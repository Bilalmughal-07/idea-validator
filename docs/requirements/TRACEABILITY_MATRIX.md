# Requirement Traceability Matrix

Status values: `Pending`, `In progress`, `Implemented but unverified`, `Testing failed`, `Blocked`,
`Awaiting human review`, `Verified`, `Merged`, `Submission-ready`.

| ID | Source | Requirement | Category | Priority | Owner | Phase | Dependencies | Acceptance / verification | Status |
|---|---|---|---|---|---|---|---|---|---|
| U1 | Project p2 | Signup, login, persisted editable profile | Functional/Auth | Mandatory | Hanan | 2 | DB/auth | Auth/profile integration tests and UI evidence | Implemented but unverified |
| U2 | Project p2 | Discover returns ranked ideas with verdict/reason | Functional | Mandatory | Bilal | 8 | M3,M6-M9,M11 | E2E Discover run with citations | Pending |
| U3 | Project p2 | Live agent, tools and spend | UX/AgenticOps | Mandatory | Hanan | 8 | M1,M3,M13 | SSE/WebSocket trace and UI evidence | Pending |
| U4 | Project p2 | Approval before expensive work | Security/UX | Mandatory | Bilal | 8 | M3,M12,M13 | Approval/decline tests and screenshot | Pending |
| U5 | Project p2 | Validate with material clarifying questions | Functional | Mandatory | Hanan | 8 | M1,M3,M6,M9 | E2E validation and question test | Pending |
| U6 | Project p2 | Verdict card with gates, scores, evidence, weights, confidence, stability | Functional | Mandatory | Bilal | 3,8 | Schema and UI evidence | Pending |
| U7 | Project p2 | What-would-make-GO and version 2 | Functional | Mandatory | Hanan | 3,8 | M11,M2 | Deterministic what-if and history test | Testing |
| U8 | Project p2 | Challenge claims against evidence | Guardrails | Mandatory | Bilal | 8 | M12,M13 | Challenge API, accepted/rejected claim, and adjustment tests | Testing |
| U9 | Project p2 | History and two-idea comparison | Functional | Mandatory | Hanan | 2,8 | DB/version schema | UI and API tests | Testing |
| U10 | Project p2 | Explain insufficient evidence without guessing | Safety | Mandatory | Bilal | 3,8 | Evidence/confidence gates | Boundary test and UI evidence | Pending |
| ARCH-001 | Project p2-3 | Each module is containerized and reachable on Kubernetes | Architecture | Mandatory | Bilal | 1,9 | Contracts/images | Manifest validation and cluster smoke test | Implemented but unverified |
| M1-001 | Project p3 | Web UI/API is only entrance; runtime API, validation, rate limits, tests | Module | Mandatory | Hanan | 2,8 | API schemas | Component/integration tests | Pending |
| M2-001 | Project p3 | Postgres users/profiles/ideas/runs; migrations; layered backend | Data | Mandatory | Hanan | 2 | DB | Migration and repository tests | Implemented but unverified |
| M2-002 | Project p3 | Redis cache with profile/rubric-aware versioned keys and visible hits | Performance | Mandatory | Hanan | 2,8 | M2 | Cache hit/invalidation test | Implemented but unverified |
| M3-001 | Project p3 | Discover/Validate testable state machines with retries/timeouts/budget stop | Orchestration | Mandatory | Hanan | 8 | M1,M12,M13 | State-machine tests and traces | Implemented but unverified |
| M4-001 | Project p3 | Scheduled/on-demand collection from at least 3 public sources | Data collection | Mandatory | Bilal | 4 | M5 | Connector/API approval tests, source metrics, and CronJob evidence | Testing |
| M5-001 | Project p3 | Controlled internet exit with allow-list, rate limit, robots, cache, sanitizer | Security | Mandatory | Bilal | 4 | NetworkPolicy | Fetch API, transport-boundary, sanitizer, and cluster denial tests | Testing |
| M6-001 | Project p3 | Hybrid search, reranking, date/source/niche filters and citations | RAG | Mandatory | Bilal | 5 | M6i | API contract tests, 20-query evaluation and regression gate | Testing |
| M6i-001 | Project p4 | Repeatable dedupe/chunk/embed/index; >=1,500 cards from >=3 sources | RAG/Data | Mandatory | Bilal | 5 | M4,M5 | Snapshot/count/ingestion evidence | Implemented but unverified |
| M7-001 | Project p4 | Named niches, monthly series, rising/flat/saturated and gaps | Analytics | Mandatory | Bilal | 6 | M6 | Trend tests and UI evidence | Testing |
| M8-001 | Project p4 | Ideator, gap analyst and skeptic with bounded evidence debate | Agents | Mandatory | Bilal | 7 | M6,M7,M12 | Debate API, bounded-turn, and replay-determinism tests | Testing |
| M9-001 | Project p4 | Four parallel scorers with rubrics, features, evidence IDs and abstention | Agents/AI | Mandatory | Hanan | 7 | M6,M10,M12 | Schema, parallelism and evidence tests | Implemented but unverified |
| M10-001 | Project p4 | Fine-tuned 1B-3B LoRA/QLoRA scorer in own container | ML | Mandatory | Hanan | 7 | M9,M10t | Training and serving evidence | Trained locally on CUDA; runtime container evidence pending |
| M10-002 | Guide p4 | >=300 examples, all dims/levels; >=60 hand-checked; split by idea | ML/Evaluation | Mandatory | Hanan | 7 | M6 | Dataset audit and labels | Verified locally; 300 examples and 60 held-out reviews recorded |
| M10-003 | Guide p4 | Compare base/fine-tuned/hosted on MAE, within-1, JSON, evidence, latency, cost | Evaluation | Mandatory | Hanan | 10 | M10 | Comparison table and non-help example | 60 paired cases verified. Numeric base accuracy is unavailable because no base responses parsed. A LoRA miss relative to hosted is documented. |
| M11-001 | Project p4-6 | Deterministic six-dimension verdict engine; no LLM verdict | Core logic | Mandatory | Hanan | 3 | Schemas/config | Unit and reproducibility tests | Implemented but unverified |
| M11-002 | Project p5 | Four hard gates and exact failure outcomes | Core logic | Mandatory | Hanan | 3 | M11-001 | Boundary tests for every gate | Implemented but unverified |
| M11-003 | Project p5 | Weights, thresholds, floor, confidence, challenge, sensitivity, what-if | Core logic | Mandatory | Hanan | 3 | M11-001 | Threshold/sensitivity tests and worked example | Implemented but unverified |
| M12-001 | Project p4 | Claim check, injection defence, input rail and approval above budget | Security | Mandatory | Bilal | 4,8 | M5,M3 | Claim/input/approval API and poisoned-page tests | Testing |
| M13-001 | Project p4 | Traces, budgets, prompt/rubric registry, evaluation, drift, dashboard | AgenticOps | Mandatory | Hanan | 10 | M3,M9,M11 | Trace/replay/metrics/drift evidence | Implemented but unverified |
| M14-001 | Project p4 | Protected main, PR workflow, Actions PR checks, Jenkins delivery/nightly | DevOps | Mandatory | Bilal | 1,9 | GitHub access | Green/failing pipeline evidence | Implemented but unverified |
| DATA-001 | Guide p4 | Official APIs first, terms/robots, limits, User-Agent, backoff, snapshots | Ethics | Mandatory | Bilal | 4 | M5 | Connector policy tests/docs | Testing |
| API-001 | Guide p2 | Public/internal endpoints and /health,/ready on every service | API | Mandatory | Hanan | 1,2 | Contracts | OpenAPI/schema tests | Implemented but unverified |
| DATA-002 | Guide p1-2 | Shared JSON schemas validate all inter-module inputs/outputs | Contracts | Mandatory | Hanan | 1 | Architecture | Contract test suite | Implemented but unverified |
| CI-001 | Guide p5 | PR lint/type/unit/UI/retrieval/Docker/scan/manifest checks are required | CI | Mandatory | Bilal | 1,9 | Tests/images | Structural delivery verifier and GitHub Actions evidence | Testing |
| CD-001 | Guide p5-6 | Jenkins build/tag/push/deploy/smoke/nightly, failure stops promotion | CD | Mandatory | Bilal | 9 | Registry/cluster | Structural delivery verifier and Jenkins logs/screenshots | Testing |
| K8S-001 | Guide p6-7 | Deployments, stateful/PVC, CronJobs/Job, ConfigMaps/Secrets, probes/resources | Platform | Mandatory | Bilal | 1,9 | Containers | Manifest/cluster evidence | Implemented but unverified |
| K8S-002 | Guide p7 | Default-deny egress; only M5 internet; DNS/service traffic allowed | Security | Mandatory | Bilal | 9 | CNI | NetworkPolicy scope verifier plus live denied/allowed network test | Testing |
| K8S-003 | Guide p6-7 | API autoscaler, rolling update, rollout undo | Platform | Mandatory | Bilal | 9 | Metrics/images | HPA/rollout policy verifier plus live rollout/rollback evidence | Testing |
| EVAL-001 | Guide p4,7 | Labelled set, human verdicts, confusion matrix, tune without overfit | Evaluation | Mandatory | Hanan | 10 | M11 | Before/after matrices and labels | Pending |
| OPS-001 | Guide p4-5 | Replay traces, budgets, drift, dashboard, behaviour tests | Ops | Mandatory | Hanan | 10 | M13 | Replay and behaviour evidence | Pending |
| GIT-001 | Guide p3 | Protected main, one issue/task, focused branches, conventional commits | Collaboration | Mandatory | Bilal | 1 | Repo access | Settings/history evidence | Testing; protected-main administration readback required |
| GIT-002 | Guide p3 | Intentional merge conflict resolved via PR with screenshot | Collaboration | Mandatory | Bilal/Hanan | 9 | GIT-001 | Conflict PR evidence | Testing; PR #79 contains the conflict-resolution evidence and remains draft |
| DOC-001 | Project p6, Guide p8 | README, report <=10 pages excluding screenshots, docs and >=3 ADRs | Documentation | Mandatory | Hanan | 11 | All modules | Document audit | Pending |
| DOC-002 | Project p1,p6 | AI usage log and contribution table match actual history | Academic integrity | Mandatory | Bilal/Hanan | Continuous | Git history | Signed table and log | Pending |
| SCREEN-001 | Project p6 | Required screenshots for GitHub, CI/CD, K8s, UI, ops, RAG and fine-tuning | Evidence | Mandatory | Bilal/Hanan | Continuous | Runtime | Screenshot matrix | Pending |
