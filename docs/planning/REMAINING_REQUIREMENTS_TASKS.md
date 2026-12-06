# Remaining Requirements Task Plan

This plan decomposes the remaining requirements from `Project.pdf`,
`Project_Guide.pdf`, the traceability matrix, and the project acceptance records.
It distinguishes implementation work from runtime, documentation, review, and
submission evidence.

## Completion rule

A task is complete only when its implementation exists, the relevant checks were
executed, runtime behavior was verified when required, documentation/evidence was
updated, and the required review or human confirmation was recorded.

`Implemented` means code exists. `Verified` requires executed evidence. `Pending`
means the required implementation or evidence has not been completed.

## Hanan-owned tasks

| ID | Task | Explanation | Acceptance criteria | Current status |
|---|---|---|---|---|
| BASE-001 | Reconcile requirements and harness | Align the PDFs, traceability matrix, project state, handoff, and checklists. | Every requirement has an owner, status, dependency, and evidence location; stale claims are removed. | In progress |
| CONTRACT-001 | Complete shared schemas | Finalize JSON/Pydantic contracts for profiles, ideas, evidence, scores, verdicts, approvals, and traces. | Guide examples validate; invalid inter-service data is rejected; schema versions are recorded. | In progress |
| CONTRACT-002 | Complete API contracts | Finish public and internal endpoint definitions plus common health/readiness behavior. | OpenAPI/schema checks pass; error shapes are consistent; every service exposes `/health` and `/ready`. | In progress |
| M1M2-001 | Complete gateway/profile foundation | Finish the gateway entrance and profile/session/cache service boundaries. | Runtime addresses are configurable; validation, rate limits, health, readiness, and component tests pass. | Implemented but unverified |
| M1M2-002 | Verify authentication and profile persistence | Verify registration, login, editable profiles, migrations, and profile-driven behavior.
| Register/login/profile integration passes; UI evidence shows saved and edited profiles. | Implemented but unverified |
| M1M2-003 | Complete cache and history | Implement profile/rubric-aware cache keys, invalidation, idea history, versions, and comparison. | Cache hits are visible; changes invalidate stale results; history and two-idea comparison work. | Implemented but unverified |
| M11-001 | Verify verdict data model | Validate six scores, confidence, evidence IDs, rubric versions, weights, and thresholds. | Scores are 0–5, confidence is 0–1, and every score cites resolvable evidence. | Implemented but unverified |
| M11-002 | Verify deterministic verdict gates | Verify evidence, feasibility, risk, and duplicate gates. | M11 alone chooses the verdict; every gate and threshold boundary has tests. | Implemented; final acceptance evidence pending |
| M11-003 | Verify stability and what-if | Verify sensitivity, confidence, challenge adjustment, “what would make GO,” and version 2. | ±20% weight changes and weakest-score perturbations are tested; what-if creates a new version. | Implemented but unverified |
| M3-001 | Complete orchestration state machines | Implement Discover and Validate with retries, timeouts, budget stops, approvals, and rerun-only-changed behavior. | State transitions are tested and every decision is traced. | Partially implemented; integration verification pending |
| M9-001 | Complete four validation scorers | Implement separate Demand/Pain, Competition/Differentiation, Feasibility, and Risk scorers. | Scorers run in parallel, use separate rubrics, cite evidence, and abstain without evidence. | Code exists; final evidence pending |
| M10-001 | Build fine-tuning dataset | Create at least 300 idea/evidence/dimension examples and check at least 60 by hand. | All six dimensions and score levels are covered; split is by idea; hand checks are recorded. | Pending |
| M10-002 | Train and serve scoring model | Train a 1B–3B LoRA/QLoRA model and serve it in its own container. | `/score`, `/health`, and `/ready` work; invalid output retries once, then falls back to the hosted model. | Pending |
| M10-003 | Compare scoring models | Compare base, fine-tuned, and hosted models. | Report MAE, within-one accuracy, valid JSON, evidence-ID correctness, latency, cost, and one non-help example. | Pending |
| M13-001 | Complete AgenticOps | Finish traces, replay, budgets, prompt/rubric registry, behavior evaluation, drift reports, and dashboard metrics. | Replay is deterministic; budget violations stop/pause; drift and dashboard outputs are retained. | Partially implemented; full evidence pending |
| E2E-001 | Complete Discover workflow | Wire profile/niche input, ranked ideas, gap evidence, debate, skeptic removal, verdict cards, live progress, and cost display. | U2, U3, U4, and U9 are demonstrated through API/UI tests and screenshots. | Pending integrated evidence |
| E2E-002 | Complete Validate workflow | Wire idea submission, material clarifying questions, retrieval, scoring, verdict, challenge, what-if, and abstention. | U5–U10 are demonstrated; unsupported claims cannot reach the verdict. | Pending |
| EVAL-001 | Create human-labelled verdict evaluation | Label clear GO, NO-GO, borderline, and thin-evidence ideas and compare system verdicts. | Labels, before/after confusion matrices, false-GO errors, and tuning decisions are recorded. | Pending |
| EVAL-002 | Complete behavior and drift evaluation | Test invalid JSON, tool timeout, empty source, poisoned page, budget violations, and drift. | Evaluation runs as a Kubernetes Job and is scheduled by Jenkins; reports are archived. | Pending |

## Bilal-owned remaining verification tasks

| ID | Task | Explanation | Acceptance criteria | Current status |
|---|---|---|---|---|
| BILAL-09 | Hosted GitHub Actions evidence | Verify current-head PR checks and preserve both green and meaningful failing runs. | Lint, type, unit, Verdict Engine, UI, retrieval, Docker/scan, and manifest checks are required and archived. | Hosted evidence pending |
| BILAL-10 | Jenkins happy path | Run checkout, full-SHA builds, scans, registry push, staging deploy, smoke test, and archiving. | Successful Jenkins log proves the exact commit was built, scanned, published, deployed, and smoke-tested. | Blocked by offline agent/registry setup |
| BILAL-11 | Jenkins failure gates | Exercise scan, deploy, and smoke failures. | Promotion stops; failed releases are not left active; rollback evidence is retained. | Pipeline implemented; hosted exercise pending |
| BILAL-12 | Nightly evaluation | Run CronJob and Jenkins-timer evaluations against the PVC-backed corpus and baseline. | Successful and failing scheduled behavior is recorded; artifacts remain available. | One-off local run exists; automatic run pending |
| BILAL-13 | Kubernetes runtime evidence | Verify workloads, services, storage, probes, resources, ConfigMaps, Secrets metadata, jobs, logs, and rollout state. | Clean deployment and complete runtime inventory are captured. | Local evidence exists; hosted/current-head evidence pending |
| BILAL-14 | NetworkPolicy proof | Prove only M5 has public internet access while DNS/internal traffic remains available. | Non-M5 public access fails and M5 public HTTPS succeeds on an enforcing CNI. | Calico local evidence exists; final current-head proof pending |
| BILAL-15 | HPA and rollback proof | Generate bounded load, observe scale-out, reject a bad rollout, undo it, and verify recovery. | Replica increase, rollout failure, `kubectl rollout undo`, health recovery, and screenshots are recorded. | Local evidence exists; final hosted/screenshot proof pending |
| BILAL-16 | Platform evidence package | Assemble corpus, retrieval, Docker, scans, Actions, Jenkins, registry, Kubernetes, NetworkPolicy, HPA, rollback, and limitation evidence. | Final audit accurately links every result and unresolved blocker. | Partially assembled |

## Shared final tasks

| ID | Task | Explanation | Acceptance criteria | Current status |
|---|---|---|---|---|
| FINAL-001 | Integrated release branch | Combine Hanan and Bilal work in dependency order. | Current-head tests pass; issues are linked; no required check or review is bypassed. | Pending |
| SCREEN-001 | Capture required screenshots | Capture GitHub, Actions, Jenkins, Kubernetes, UI, AgenticOps, RAG, and fine-tuning evidence. | Every screenshot has a requirement ID, caption, date, procedure, and redacted secrets. | Pending |
| DOC-001 | Complete documentation package | Finish README, report, ADRs, AI log, failure log, traceability, and final audit. | Report is at most 10 pages excluding screenshots; at least three ADRs exist; known limitations are honest. | Pending |
| DOC-002 | Complete contribution records | Record actual ownership, PRs, reviews, hours, roll numbers, and signatures. | Contribution table matches Git history and is signed by both members. | Pending |
| REVIEW-001 | Complete genuine cross-member review | Bilal reviews Hanan work and Hanan reviews Bilal work on the exact latest commit. | Review identity, commit SHA, review state, findings, and resolution are recorded. | Pending for remaining current-head work |
| SUBMISSION-001 | Final acceptance audit | Check every mandatory requirement before submission. | 1,500 cards/3 sources, 20 retrieval queries, 300 training examples, 60 hand checks, model comparison, CI/CD, Kubernetes, screenshots, reviews, and signatures are all evidenced. | Not submission-ready |

## Execution order

1. Finish contracts and reconcile the state records.
2. Complete M9 scorer integration.
3. Complete the M10 dataset, training, serving, and comparison.
4. Complete M3 orchestration and M13 AgenticOps.
5. Complete Discover and Validate end-to-end workflows.
6. Run labelled evaluation and tune M11.
7. Complete Bilal’s hosted Actions, Jenkins, registry, and deployment evidence.
8. Capture all required screenshots.
9. Complete the report, ADRs, AI log, and signed contribution table.
10. Perform the final audit and merge only when all mandatory checks and reviews pass.

## Main remaining blockers

- Hanan’s M10 training, labelled evaluation, and model comparison are not yet evidenced.
- Full integrated UI/AgenticOps acceptance evidence is incomplete.
- Jenkins agent connectivity and hosted registry delivery are not working yet.
- Current-head CI and required cross-member review evidence must be refreshed after new commits.
- Final screenshots and signed human contribution records remain outstanding.
