# Session Handoff

## Local Kubernetes launcher

- Run `./scripts/start_local_kubernetes.ps1` from PowerShell after restarting Windows. It uses
  the saved local kind cluster, verifies `fine-tuned-lora@m10`, and opens the application.
- Verified the launcher in Windows PowerShell with the existing port 18080 forward and a
  temporary fresh port-forward. It preserves the cluster, volumes, and deployed images.

## Local workspace sidebar

- The top-right Sidebar button opens and closes the slide-out navigation. The drawer starts
  closed and also closes after navigation, an outside click, or Escape. Verified in the local
  Docker browser preview. All 15 frontend tests and the production build passed.

## Local rubric rehearsal

- `feat/hanan/workspace-onboarding` contains the account workspace, actionable errors, gateway
  rate limiting and runtime API prefix, Redis verdict cache, verdict gates and estimate-only
  revision, coverage notes in both workflows, and stored trace details.
- The isolated Compose preview passed `scripts/smoke_rubric_preview.py`. Python passed 201 tests,
  frontend passed 14, and Ruff, mypy, and the frontend bundle passed. Calico staging remained
  available on the previously delivered release.
- The local release configuration assigns eleven application images to eleven deployments, and
  the dedicated Tool Gateway image built and passed readiness. A separate controlled preview run
  successfully used Groq after the primary endpoint failed.
- `docs/evidence/RUBRIC_WALKTHROUGH.md` maps all rubric rows and identifies what still requires
  delivery, a live demo, or both students. Keep this later rehearsal separate from the submitted
  revision and retain it locally as requested.

## Bilal staging acceptance follow-up, 2026-12-06

- Separate branch `devops/bilal/live-staging-acceptance`, based on staging PR #114.
- Calico and metrics-server rolled out in disposable context `kind-iv-calico-stage`.
  The user successfully redeployed after Docker recovered. Ten SHA-tagged images were pushed to
  the loopback registry, all eleven deployments were ready, and corpus audit and smoke completed.
- The pipeline now archives per-image pushes and live pod image IDs, checks the promoted tags,
  and probes all eleven applications. Structural delivery checks and 32 platform tests passed.
- The fresh Calico run verified eleven deployments and public HTTPS from M5 only. The HPA run
  measured 2, 4, and 5 actual replicas and removed the load job. The raw results are checked in,
  and the screenshot is in the local archive. The local Jenkins image includes Timestamper, a dependency
  identified by the controller's live Jenkinsfile validator.
  See `docs/evidence/STAGING_ACCEPTANCE_2026-12-06.md`.
- Local Jenkins build #4 passed image scanning and publication, promotion, smoke and rollback,
  and 20 of 20 on-demand retrieval cases. Clean-artifact builds #8, #9 and #10 verified the
  controlled scan, deployment and smoke failure gates. Timer-triggered build #13 passed all 20
  retrieval cases. The course guide permits local Jenkins with SCM polling. After the staging PRs
  merge, verify a delivery run from the merged `dev` SHA. Captions and screenshot sources are in
  `docs/evidence/SCREENSHOTS_2026-12-06.md`.

## Architecture remediation, 2026-12-05

- Current work is draft PR #114, issue #113, branch `fix/bilal/staging-architecture`.
  Dependency PR #112 is still open. At `b9477c7`, all three hosted workflows passed.
  Full Python regression passed 175 tests; latest platform rerun passed 32, Ruff
  and mypy passed. Follow-up edits require fresh hosted checks.
- All ten rebuilt application images passed the configured Trivy HIGH/CRITICAL
  vulnerability and secret scan. An earlier gateway scan found six fixable OpenSSL
  findings; full before/after reports are retained. Dockerfiles refresh OS packages,
  with per-build refresh keys in Jenkins and Actions to prevent stale package layers.
- Effective GitHub rules for both main/dev are now verified: one approval, strict
  required checks, PRs, deletion and force-push protection. The repo is public.
  Historical private-plan and exhausted-minutes entries below are superseded.
- Local runtime remains incomplete: Docker restarted during deployment/scanning.
  Recovery using `.staging-state/architecture-secure-release.json` later succeeded,
  deleting only applications introduced by that failed release and retaining PVCs.
  The next deployment failed before mutation on a TLS/API timeout. No Calico
  workload-denial, current automatic schedule or hosted delivery success is claimed.
- Private kubeconfig is `.staging-state/architecture-kubeconfig`, context
  `kind-idea-validator-architecture`. An isolated loopback relay container maps
  127.0.0.1:18443 to that cluster's API with normal TLS validation. Do not change
  or stop the separate pre-existing `iv-m5-check-control-plane` cluster.
- After Docker resources were raised to 8 GB/4 CPUs, the isolated cluster completed
  the live acceptance path. Calico M5-only egress passed; all required workloads,
  storage, services, policies and CronJobs passed inventory; smoke passed; controlled
  rollback rejected a bad gateway image, undid it and passed smoke. A scheduled
  retrieval Job completed with `succeeded=1`, 20/20 and `quality_gate=True`; its
  original suspended schedule was restored. HPA metrics and bounded load observed
  replicas 2 -> 3 -> 4 -> 5, and the load Job was cleaned up.
- Metrics-server was installed from the official v0.9.1 manifest. Because kind's
  kubelet certificate is signed by an unavailable node-specific CA, the disposable
  cluster used `--kubelet-insecure-tls` after hostname verification also failed.
  This is explicitly local evidence; hosted staging must use a trusted kubelet CA.
- A stopped local Jenkins linter maps 127.0.0.1:18502 to port 8080; this is not
  evidence of a delivery controller. The user does not know an existing hosted
  Jenkins/registry setup. The runbook now explains where to find/create settings;
  proposed GHCR prefix is `ghcr.io/bilalmughal-07/idea-validator`. No registry
  publication is claimed and no credentials were requested or exposed.
- Root `docker-compose.yml` now contains an opt-in `jenkins` profile that publishes
  127.0.0.1:18502 to Jenkins HTTP and 127.0.0.1:50000 to inbound agents. The
  existing container still needs a volume-preserving recreation using that profile;
  agent connectivity is not yet claimed.

- Issue #113 tracks `fix/bilal/staging-architecture`, based on PR #112's current
  implementation. PR #112 remains open as of this session's API readback.
- Implemented explicit Kubernetes context selection throughout Jenkins and runtime
  verifiers, actual-workload M5-only probes, complete deployment inventory validation,
  strict HPA metrics/replica evidence, bounded load generation and cleanup, and a
  persistent deployment/CronJob recovery journal. Nightly evaluation blocks promotion;
  schedules activate only after runtime gates. Scan reports are archived.
- Added `deploy/kind-calico.yaml`, a safe separate-cluster bootstrap, and
  `docs/architecture/STAGING_RUNBOOK.md`. The initial operator installation hit an
  admission API mismatch; the supported manifest installation recovered and Calico's
  node DaemonSet became available. Application enforcement tests remain unverified.
- Initial regression passed 173 Python tests; the final rerun passed 175. Live
  Jenkins/registry and automatic scheduling evidence remain pending; image scans
  have now executed and passed. User-modified AGENTS.md and the
  pre-existing rollout-policy evidence remain unstaged.

## Remaining Hanan implementation, 2026-12-05

- M10-003 now has a comparison evaluator for executed base, fine-tuned and hosted rows. It refuses
  incomplete model sets and reports MAE, within-one, JSON validity, citation correctness, latency,
  cost and non-help cases.
- M13 now exposes replay outputs from persisted traces. EVAL-001 adds a reviewer-metadata-gated
  verdict confusion matrix and false-GO report. EVAL-002 adds deterministic timeout, budget and
  drift checks for scheduled evaluation.
- Focused tests pass (37), Ruff passes, and the behavior evaluator passed. Bilal verified all 60
  held-out records; the audit reports 10 checks per dimension and `ready_for_training=true`. A
  CUDA-backed QLoRA run completed 720 steps and wrote a real adapter plus manifest. Base and
  fine-tuned predictions were executed for all 60 held-out cases; hosted rows and the final
  three-model comparison remain pending because no hosted scorer endpoint is configured.

## Hanan M10 implementation, 2026-12-05

- M10-001 now accepts real evidence-backed labels and an explicit hand-check manifest. The audit
  records source provenance, evidence coverage, all six dimensions and score levels, idea-isolated
  splits, and hand-check metadata. Synthetic starter rows remain deliberately not training-ready.
- M10-002 now includes a guarded `scripts.train_lora` command, optional ML dependencies, a local
  LoRA/QLoRA model adapter with one invalid-output retry, hosted-scorer fallback, deterministic
  baseline fallback, and `services/scoring/Dockerfile.ml`.
- Focused M10 tests pass (19), the full regression suite passes (176), Ruff passes, and
  documentation verification passes. The QLoRA manifest records CUDA, a 1,100,048,384-parameter
  base model, rank 16, learning rate 2e-4, three epochs, batch size 1 and validation loss.
- The hosted comparison runner is now implemented in `scripts/capture_hosted_predictions.py` and
  requires only an authorized `M10_HOSTED_SCORER_URL`; the token, if needed, stays in the runtime
  environment. The deterministic AgenticOps behavior report passed timeout, budget and drift checks
  locally; scheduled/nightly execution remains external evidence.

## Acceptance remediation, 2026-12-04

- Current branch `devops/bilal/acceptance-evidence` is based on merged `dev` and contains a
  retrieval/corpus remediation plus actual runtime evidence. User-modified `AGENTS.md` and the
  pre-existing rollout policy evidence file remain preserved and unstaged.
- The v2 public-source refresh passed the 1,500-card/three-source corpus gate. Snapshot hash,
  source counts, collection failures, index quality, and the 20/20 retrieval result are recorded
  in `docs/evidence/ACCEPTANCE_EVIDENCE_2026-12-04.md` and its JSON summary.
- Retrieval fixes include title/summary keyword candidate indexing, searchable evidence text,
  term-coverage top-k selection, and bounded inflection forms. Full regression passed 163 tests,
  Ruff, mypy, documentation, delivery, Docker-contract, scheduled-contract, and manifest checks.
- Docker Compose built all 11 application images. Live cluster verification passed. Controlled
  rollback passed. A temporary four-pod load test produced genuine HPA scale-out from 2 to 4 and
  then 5 replicas; the load pods were deleted afterward.
- The live NetworkPolicy probe failed only the non-collection public-denial assertion because the
  Docker Desktop cluster uses `kindnet`. Do not mark CNI enforcement verified.
- Hosted Jenkins/registry/Trivy evidence remains unavailable. The suspended live retrieval CronJob
  was patched to the current image and `--input` PVC contract; a one-off Job created from it passed
  the refreshed 20/20 evaluation. Automatic nightly scheduling remains unverified. No screenshots
  or human-signature evidence is claimed.

## Dependency stack merged, 2026-12-03

- The final open dependency stack was merged into `dev` in order: #92, #93, #95, #96, #97, #99, #101, #103 and #107. PR #90 was also completed earlier in this session.
- Each PR was retargeted to `dev` only after its predecessor was merged. The merge account was the authorized opposite member: Bilal merged Hanan-authored PRs and Hanan merged Bilal-authored PRs.
- Exact-head approvals were verified before each merge. Hosted required checks were green for every merged PR. PR #92's profile-image Trivy job initially failed because the vulnerability database mirror returned HTTP 429; the failed job was rerun and passed.
- The implementation stack has no open PRs; documentation PR #109 is open from Hanan on `docs/bilal/remaining-work-plan`, assigned to Bilal, and linked to issue #108. The `dev` branch is at `2b9e3459477438107f645fdc0f926af4f87d8d59`.
- Remaining work is acceptance evidence and repository configuration: hosted Jenkins/registry/nightly/staging proof, live Kubernetes enforcement and rollback proof, human/model evidence, and branch protection once the repository plan permits it.
- BILAL-02 local remediation is committed on the current work branch: `.github/workflows/quality.yml` cancels superseded runs, supports manual recovery dispatch, and caches pip dependencies. Hosted verification remains blocked by the exhausted Actions allocation; do not record a green run until one executes after reset or budget approval.
- BILAL-03/BILAL-04 local remediation is complete in code: corpus snapshots now sort deterministically and emit a hash-bound manifest; audits validate dates, stable IDs, sanitization, secret-free fields, and manifest inventory; connectors and M5 fetch retry transient failures with bounded backoff; GitHub records `created_at` as publication time. The seven-card live probe passed, but a new 1,500-card snapshot still needs to complete.
- BILAL-05/BILAL-06 local remediation is committed: index manifests validate snapshot hash, stable IDs, URL uniqueness, index counts and citation metadata; retrieval evaluation compares against the committed baseline and supports actual snapshots; trend reports record hash, date/tag coverage, source counts and monthly classifications. The fixture gate passed 20/20, while the legacy snapshot passed 6/20 actual cases and has 1,202/1,500 dated cards. Do not mark RAG acceptance verified until the refreshed corpus and quality decision are complete.
- BILAL-07/BILAL-08 local remediation is implemented: debate deduplicates evidence IDs and rejects prompt-injection statements, claim checks sanitize and size-bound evidence, approval gates reject non-finite costs, the six-image Docker contract verifier passes, Actions tags images with `${{ github.sha }}`, and `docker compose build --parallel` built all six images with Docker Engine 29.9.3. Local Trivy and hosted scan evidence remain pending.
- BILAL-09/BILAL-10 local remediation is implemented: GitHub Actions has explicit Verdict/retrieval gates and always-uploaded JUnit/evaluation evidence; Jenkins validates a full commit SHA, builds/scans/pushes SHA-tagged images when enabled, deploys those exact tags to staging, runs smoke/rollback logic, and archives evidence on every outcome. Hosted GitHub/Jenkins execution is not claimed without quota and external registry/cluster access.
- BILAL-11/BILAL-12 local remediation is implemented: Jenkins supports controlled scan/deploy/smoke failures that stop promotion and roll back every service, while `verify_scheduled_evaluation.py` validates both CronJobs, baseline comparison, PVC-backed reports, bounded retries, and failure history. Live Jenkins failure exercises and Kubernetes scheduled success/failure runs remain pending.
- BILAL-12's real local evaluation passed 20/20 against the committed baseline. BILAL-14's live probe reached the kind cluster: internal retrieval access and collection HTTPS passed, but non-collection HTTPS was allowed too. The cluster runs kindnet, which is not enforcing the NetworkPolicy; do not mark K8S-002 verified until a capable CNI is selected and the probe passes.
- BILAL-13 live local cluster evidence passed for namespace, workloads, storage, services, scheduled resources, configuration metadata, logs and rollout status. The Jenkins runtime stage now archives the machine-readable report.
- BILAL-15 live local evidence passed for metrics-server availability, controlled bad-rollout rejection, `kubectl rollout undo`, recovery and health smoke. The HPA remained at its two-replica floor during the low-load run, so no scale-out event is claimed; hosted Jenkins and screenshot evidence remain pending.
- BILAL-16 assembled `docs/evidence/FINAL_AUDIT_2026-12-04.md` and its JSON index. The package links the evidence set and explicitly records the failed NetworkPolicy probe, RAG quality limitation, hosted CI/Jenkins gaps, M10 gaps, screenshot gaps, branch-protection limitation and pending human signatures. It is not a release approval.
- The latest bounded corpus refresh wrote a separate 455-card, two-source snapshot. Its manifest and integrity checks passed, but the required count/source audit failed and the retrieval gate passed only 5/20. Do not replace the baseline with this partial snapshot.
- The HPA observer now records bounded read-only samples. The 15-second live run collected four samples at two replicas and 2–3% CPU; metrics-server was available, but no scale-out occurred.

## Historical pre-stack merge gate, 2026-12-03

- PR #83 merged as `8909313` after current-head Bilal approval.
- PR #87 final Bilal head `0679700` passed all hosted checks, received fresh Hanan approval, and merged as `181b4df`.
- GitHub now reports 11 open stacked PRs: #89, #90, #92, #93, #95, #96, #97, #99, #101, #103 and #107.
- PR #89 is now closed/merged into its old stacked base, not directly into `dev`; its implementation is present on the #92 stack and will be integrated when #92 is reconciled to `dev`.
- PR #90 was retargeted to `dev`, reconciled with Bilal-authored commit `347ee47`, and passed the full hosted suite. Fresh Hanan approval is pending; the older Hanan approval does not match the current head.

## Historical integration audit, 2026-12-03

- GitHub currently has 13 open PRs. PRs #25, #28, #31, #34, #37, #40, #43, #46, #49, #52, #55, #58, #61, and #64 were merged by the owner after the earlier reconciled merges #79, #78, #85, #14, #18, and #21. PR #67, #70, #73, and #86 were subsequently merged only after current green workflows and recorded cross-member approvals.
- PR #83 (Hanan) and PR #87 (Bilal) have final reconciled heads with all hosted checks green. Fresh cross-member reviews are requested; the visible approvals are stale because they predate the final reconciliation commits, so neither PR is merge-ready until its exact current head is reviewed.
- PRs #87, #89, #92, #93, #95, #96, #97, #99, #101, and #103 were moved from draft to ready for peer review after successful hosted workflows were confirmed. No approvals were added in this audit.
- The twenty earlier Bilal phase drafts feed into consolidated PR #79. PR #79 still has a `CHANGES_REQUESTED` review and requires hosted delivery evidence. PR #90's approved fix is absent from the newer feature stack and its current base conflicts; reconcile it separately before integration.
- Branch protection remains unavailable on this private-repository plan. The local Hanan challenge-version worktree has uncommitted changes and was preserved.
- Review requests were successfully applied to all 36 open PRs using the opposite member account. Hanan was re-requested on every Bilal-authored PR and Bilal on every Hanan-authored PR.
- A Bilal remediation attempt was opened as `#106` from `fix/bilal/platform-evidence`. Its first hosted run correctly failed because the older base lacked the frontend lockfile and separate orchestration/scoring service directories. The branch was closed as a red duplicate; the complete implementation is already on #87, which has a fresh Hanan review request and an explanatory comment.
- PR #83 was retargeted to `dev`, resolved with final Hanan-authored commit `be008ba`, and passed its hosted suite. PR #86 was retargeted to `dev`, resolved with Hanan-authored commit `e1df613`, passed its hosted suite, and merged as `69c9b3a` after current Bilal approval. PR #87 was retargeted to `dev`, resolved with final Bilal-authored commit `d2d6504`, and passed 21 hosted checks. Bilal is requested on #83; Hanan is requested on #87. Fresh reviews on these final heads remain the only gate before merging them.
- Issue #104 is linked to Hanan PR #107 (`925f1dc`), which passed 142 Python tests, Ruff, mypy, schema export, frontend lint/typecheck, 10 frontend tests, and the production build. Bilal has been requested on #107. Issue #1 was closed with an evidence comment because its baseline work has no dedicated feature PR.
- PR #14 was retargeted to `dev` as the first dependency-chain test and became `CONFLICTING`. PRs #14-#73 are historical branches already represented by merged PR #79; they require individual diff reconciliation before any merge decision.
- PR #14 was reconciled to current `dev` and merged as `adb4a335`. PR #18 was reconciled with current `dev` in Bilal-authored commit `005d748`, received fresh Hanan approval, and merged as `461032d`. PR #21 was then reconciled with current `dev` in Bilal-authored commit `3260691`, received fresh Hanan approval, and merged as `d6096f7`. PR #25 was reconciled with current `dev` in Bilal-authored commit `c2aa6ab`; all 14 hosted checks passed and Hanan was re-requested on the new head.
- PRs #25, #28, #31, #34, #37, #40, #43, #46, #49, #52, #55, #58, #61, and #64 are now closed by owner merges. PR #67 was reconciled with current `dev` in Bilal-authored commit `5aabc7d`, received fresh Hanan approval, and merged as `fd385d2`. PR #70 was reconciled with current `dev` in Bilal-authored commit `eca1372`; all 14 hosted checks passed and Hanan was re-requested on the new head.

## Current integration work

- On 2026-12-02, `dev` was created at `2de1b3d` from `main`. The root drafts #78 and #79 were
  retargeted to `dev`, and dependent drafts #86 and #87 retain their existing bases. The proposed
  rules now cover both long-lived branches. The owner received HTTP 403 applying the ruleset,
  and GitHub readback reported both branches unprotected; the private-repository plan does not
  permit enforcement. PRs #79, #78, and #85 were subsequently merged into `dev` only after their
  hosted checks and cross-member approvals were verified.
- Bilal's PR #87 (`ci/bilal/frontend-quality-gate`) adds the hosted frontend gate for issue #82.
  The `check:web` command runs lint, strict JavaScript type checking, interaction tests, and the
  production build. GitHub Actions also runs the npm dependency audit. The repository's proposed
  ruleset lists nine quality checks, including the six container jobs. Run 46584378631 passed
  the previous eight hosted checks at `82fbbf1`. The integrated workflow now also runs a Compose smoke test against
  a dedicated retrieval fixture. Hanan is requested for review.
- Issue #7 tracks the combined core and platform verification on `fix/hanan/core-platform-integration`.
  Hanan's #78 and #85 and Bilal's #79 retain their original commits. Hanan's frontend gate is in #83
  and the frontend CI follow-up is Bilal's #82.
- The trial merge required five planning and handoff conflict resolutions. The initial combined
  Python suite passed 103 tests. See the CI remediation audit for historical failed runs.
- Reproduce the local runtime check with `python -m scripts.smoke_core --base-url http://127.0.0.1:18432`
  against a disposable Compose project with `GATEWAY_PORT=18432`. Start `gateway` and its dependencies
  with `docker compose up --build --wait gateway`, then copy the collected corpus to
  `/var/lib/idea-validator/corpus/cards.jsonl` in the retrieval container before running the smoke test.
  Use a niche supported by that snapshot. The test creates a disposable account and prints only a
  summary of the verdict, citations, score count and trace count.
- Hanan's approved-cost workflow and event response are covered by component tests. Live streaming,
  persistent run history, human label checks and trained model evidence remain pending.

## Earlier GitHub readback (2026-12-01)

- `main` is the repository default branch. The private-repository branch-protection request is
  blocked by GitHub's Pro-plan requirement; no protected-main claim is made.
- The consolidated open issue set is 19 Bilal phase issues, Hanan core issue #7, and baseline issue
  #1. Superseded issue records are closed.
- PR #79 is the consolidated Bilal phase PR. It is open as a draft from `Bilalmughal-07` on the
  professional `workflow-github-state` branch, retargeted to `main`, and requests Hanan review.
- PR #78 is the single active Hanan core PR. It is open as a draft from `ranahananshafique` on the
  professional `phase-3-m2-implementation` branch and requests Bilal review.
- Bilal PRs #14, #18, #21, #25, #28, #31, #34, #37, #40, #43, #46, #49, #52, #55, #58, #61,
  #64, #67, #70 and #73 were restored to open draft state after the consolidation pass. Their commits
  remain in the repository history; no merge or approval was performed.

The detailed implementation bullets below record earlier phase work. Each phase requires genuine
cross-member review before merging.

## Historical implementation evidence

- Both authoritative PDFs were extracted completely and all 14 rendered pages were visually
  inspected.
- The GitHub repository `Bilalmughal-07/idea-validator` is private and accessible with
  administrative permissions; the baseline and Phase 1 branches are pushed.
- Local workspace is on `workflow-github-state`, tracking the pushed branch. The two PDFs are
  committed as authoritative sources and temporary renders remain ignored.
- Requirements analysis, traceability, plans and harness instructions have been created.
- Phase 1 branch `codex/phase-1-contracts` contains strict contracts, JSON Schema exports, a gateway
  run lifecycle skeleton and a pinned Dockerfile. The branch passed 9 tests, Ruff, docs verification,
  image build and non-root container smoke checks.
- Phase 2 branch `codex/phase-2-profile-cache` adds auth, profile persistence, migrations, cache keys,
  metrics, tests, and a pinned profile Dockerfile. It passes 15 tests, Ruff, mypy, schema export,
  docs verification, image build and non-root container smoke checks.
- Hanan-owned issues #7, #9 and #10 are open and assigned to `ranahananshafique`; no Hanan PR has
  been opened because the active GitHub session is Bilal's.
- Bilal-owned issues #11, #12 and #13 are open and assigned to `Bilalmughal-07`; draft PR #14 is
  open from Bilal and Hanan review is requested. PR #8 was closed because its author/session did not
  match the Hanan-owned commits.
- Bilal-owned issues #15, #16 and #17 are open and assigned to `Bilalmughal-07`; draft PR #18 is
  open from Bilal and Hanan review is requested.
- Bilal-owned issues #19 and #20 are open and assigned to `Bilalmughal-07`; draft PR #21 is open
  from Bilal and Hanan review is requested.
- Bilal-owned issues #22, #23 and #24 are open and assigned to `Bilalmughal-07`; draft PR #25 is
  open from Bilal and Hanan review is requested. The platform foundation passed 45 tests, Ruff,
  mypy, docs verification, Compose config parsing and Kubernetes client dry-run; live CI, image
  scanning, Jenkins, CNI enforcement and cluster evidence remain unverified.
- Bilal-owned issues #26 and #27 are open and assigned to `Bilalmughal-07`; draft PR #28 is open
  from Bilal and Hanan review is requested. The branch adds the Trivy CI gate and Jenkins delivery,
  nightly, smoke and rollback pipeline; live Trivy, Jenkins, registry, cluster, nightly and rollback
  evidence remain unverified.
- Bilal-owned issues #29 and #30 are open and assigned to `Bilalmughal-07`; draft PR #31 is open
  from Bilal and Hanan review is requested. The branch adds the gateway HPA, rolling-update policy,
  and credential-free cluster evidence report. Manifest-only evidence passes; local kubectl is
  blocked by the protected kubeconfig and live metrics-server/CNI/rollout/rollback evidence remains.
- Bilal-owned issues #32 and #33 are open and assigned to `Bilalmughal-07`; draft PR #34 is open
  from Bilal and Hanan review is requested. The live collector produced 1,500 cards from Hacker
  News, GitHub, and Dev.to, and the provenance/uniqueness audit passed. The raw snapshot remains
  ignored locally and must be archived with final submission evidence if required.
- Bilal-owned issues #35 and #36 are open and assigned to `Bilalmughal-07`; draft PR #37 is open
  from Bilal and Hanan review is requested. The retrieval index rebuild produced 1,526 chunks,
  6,256 keyword terms, and 1,526 deterministic vectors with zero duplicate cards; the 20-query
  quality gate remains passing.
- Bilal-owned issues #38 and #39 are open and assigned to `Bilalmughal-07`; draft PR #40 is open
  from Bilal and Hanan review is requested. The branch adds collection/evaluation CronJobs and a
  PVC; 26-manifest evidence and scheduled-command container smoke checks pass, but live CronJob,
  PVC, and cluster evidence remain unverified.
- Bilal-owned issues #41 and #42 are open and assigned to `Bilalmughal-07`; draft PR #43 is open
  from Bilal and Hanan review is requested. The branch adds the public API terms/robots record and
  secret-free collection metrics. A live bounded probe passed across all three sources; scheduled
  metrics and live NetworkPolicy evidence remain unverified.
- Bilal-owned issues #44 and #45 are open and assigned to `Bilalmughal-07`; draft PR #46 is open
  from Bilal and Hanan review is requested. The corpus-backed M7 report rebuilt 1,500 cards with
  deterministic tags and monthly classifications; publication timestamps are concentrated in
  November 2026, so the result is snapshot analytics rather than longitudinal market evidence.
- Bilal-owned issues #47 and #48 are open and assigned to `Bilalmughal-07`; draft PR #49 is open
  from Bilal and Hanan review is requested. The collection service now has an explicitly approved,
  bounded `POST /collect`, secret-free `GET /collect/metrics`, and corpus PVC wiring in Compose and
  Kubernetes. API, static, manifest, and collection-image smoke checks pass; live Kubernetes and
  production source-run evidence remain unverified.
- Bilal-owned issues #50 and #51 are open and assigned to `Bilalmughal-07`; draft PR #52 is open
  from Bilal and Hanan review is requested. The retrieval service now loads the shared corpus,
  exposes bounded `POST /search` and `GET /index/status`, returns citation-complete evidence, and
  fails closed for missing or invalid snapshots. The container loaded the verified 1,500-card
  snapshot; live Kubernetes evidence remains unverified.
- Bilal-owned issues #53 and #54 are open and assigned to `Bilalmughal-07`; draft PR #55 is open
  from Bilal and Hanan review is requested. The guardrails service now exposes typed `POST /check`
  and `POST /approval` contracts for cited claims and above-budget work. API tests and container
  smoke calls pass; live Kubernetes and gateway integration remain unverified.
- Bilal-owned issues #56 and #57 are open and assigned to `Bilalmughal-07`; draft PR #58 is open
  from Bilal and Hanan review is requested. The agents service now exposes bounded `POST /debate`
  and `POST /debate/replay` contracts with deterministic role turns and replay digests. Tests and
  container smoke calls pass; live Kubernetes and gateway integration remain unverified.
- Bilal-owned issues #59 and #60 are open and assigned to `Bilalmughal-07`; draft PR #61 is open
  from Bilal and Hanan review is requested. The collection service now exposes policy-bound
  `POST /fetch` and secret-free `GET /fetch/metrics`, with transport-isolation, caching, rate-limit,
  timeout, and sanitizer tests. Live Kubernetes NetworkPolicy evidence remains unverified.
- Bilal-owned issues #62 and #63 are open and assigned to `Bilalmughal-07`; draft PR #64 is open
  from Bilal and Hanan review is requested. The guardrails service now exposes `POST /challenge`
  with keep/remove outcomes and the shared bounded challenge adjustment. The shared-schema image and
  container endpoint pass; live Kubernetes and gateway integration remain unverified.
- Bilal-owned issues #65 and #66 are open and assigned to `Bilalmughal-07`; draft PR #67 is open
  from Bilal and Hanan review is requested. The repository now verifies its Actions/Jenkins delivery
  contracts structurally, runs that verifier in both validation paths, and records a machine-readable
  artifact with `live_runs_verified: false`. Live runners, registry, and Kubernetes execution remain
  unverified.
- Bilal-owned issues #68 and #69 are open and assigned to `Bilalmughal-07`; draft PR #70 is open
  from Bilal and Hanan review is requested. The branch adds a manifest-only NetworkPolicy verifier,
  CI/Jenkins/Make integration, and machine-readable evidence. The verifier passes, but live CNI
  enforcement remains unverified.
- Bilal-owned issues #71 and #72 are open and assigned to `Bilalmughal-07`; draft PR #73 is open
  from Bilal and Hanan review is requested. The branch adds a manifest-only HPA and rollout-policy
  verifier, CI/Jenkins/Make integration, and machine-readable evidence. Static checks pass, but live
  metrics-server and rollout/rollback execution remain unverified.
- Bilal-owned issues #74 and #75 are open and assigned to `Bilalmughal-07`; draft PR #79 is open
  from Bilal and Hanan review is requested. The PR records the GitHub branch/protection readback and
  resolves an intentional documentation conflict in `harness/VERIFICATION_MATRIX.md` via merge
  commit `47a9544`; GitHub reports the PR as mergeable. The default-branch/protection requirement
  remains unverified.
- Hanan core issue #7 is tracked by draft PR #78, authored by `ranahananshafique` from
  `phase-3-m2-implementation`; Bilal is requested as reviewer. Superseded Hanan issues #9 and #10
  are closed. The branch passes its current verification suite; no merge or approval has been
  performed. Replacement PRs #76 and #77 were closed after their head branches were renamed.

- The issue backlog was consolidated to one issue per phase: 19 open Bilal phase issues, Hanan core
  issue #7, and baseline issue #1 remain. Superseded duplicate issue records were closed without
  creating replacements.

## Open decisions / human actions

- Confirm Hanan's exact GitHub username spelling and both members' roll numbers.
- Decide whether source PDFs should be kept in the repository or only referenced in local submission
  materials.
- Choose kind/minikube/k3d with a NetworkPolicy-capable CNI.
- Confirm available hosted-model/API credentials without placing them in Git.

## PR review readback (2026-12-02)

- The connected GitHub review identity and local Git commit identity are `Bilalmughal-07`, with
  `muhammadbilalali774@gmail.com` as the repository email. No token or password was exposed.
- Bilal submitted genuine peer reviews on Hanan PRs: #78 requested changes, #83 approved, #85
  approved, #86 requested changes, and #89 approved.
- #78 needs a sensitivity regression fix because its score perturbation path reuses stale gates;
  its gateway run and trace state is also in memory.
- #86 needs the missing service deployment boundaries and persistent cross-replica run state before
  it can claim a complete core/platform integration.
- Bilal-authored PRs #14, #18, #21, #25, #28, #31, #34, #37, #40, #43, #46, #49, #52, #55,
  #58, #61, #64, #67, #70, #73, #79, #87 and #90 were not self-reviewed. They require genuine
  Hanan-account review; their documented live-evidence gaps remain material.

## PR review readback (2026-12-03)

- GitHub reports all ten open Hanan PRs as approved. The eight new approvals were AI-assisted and submitted under `Bilalmughal-07`. Existing Bilal approvals on #83 and #85 still matched the current commits.
- New GitHub review IDs: #78 6164513699, #86 6164514505, #89 6164514966, #92 6164515493, #93 6164515940, #95 6164516378, #99 6164516802, and #101 6164517279.
- #78 corrected sensitivity gate recomputation and added persisted run state. #86 added separate service deployments and a hosted PostgreSQL check across two gateway and orchestration replicas. A fresh Kubernetes run for #86 remains open.

## Next executable steps

### Hosted model comparison update (2026-12-06)

The Groq runner completed 60 hosted calls to `openai/gpt-oss-20b` after switching to HTTPX.
The comparison confirms 180 responses across 60 matched cases and preserves all scoring failures.
Eight focused tests, lint, and type checks passed. Results and hashes are documented in
`docs/evidence/M10_MODEL_COMPARISON_2026-12-06.md`. The base emitted zero scorable outputs, which
prevents a numeric accuracy comparison with base. The credential is in the ignored `.env`.

1. Obtain Hanan review for consolidated Bilal PR #79 and the remaining Bilal-authored PRs; correct GitHub default/protected main.
2. Collect fresh Kubernetes runtime evidence for the updated integration in Hanan PR #86.
3. Run PostgreSQL/Redis integration and collect frontend evidence for M2.
4. Collect live Bilal Jenkins scan/deploy/nightly/rollback evidence and Kubernetes/CNI evidence.
5. Enable GitHub Pro or make the repository public, then configure protected-main checks before merging feature work.
# Final release work, 6 December 2026

- Post-merge Jenkins staging build 16 delivered `d3fa07a` with the baseline scorer.
  The separate staging Ingress check passed for the UI and `/api/ready`.
- Hanan supplied the 12 verdict labels. The corpus-backed M11 results are in
  `eval/verdict/calibration.json`. Holdout agreement remains 2/4 and false GO is zero.
- The release branch adds PVC-backed vectors, post-ingestion drift, expanded scheduled evaluation,
  and model-image promotion. The latest release requires current-head review and live verification.
