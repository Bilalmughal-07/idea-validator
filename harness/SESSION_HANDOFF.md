# Session Handoff

## Verdict review follow-up

- PR #78 now recomputes the hard gates for score perturbations. Tests reproduce both directions
  across the duplicate threshold and verify the same perturbations are stable without a duplicate.
- PR #78 now stores run checkpoints through M2 when `RUN_DATABASE_URL` is configured. Applying
  migration `002_run_states.sql` and running the full suite against local PostgreSQL passed 56
  tests, including approval resume after restart, a two-repository race and interrupted-run expiry.
- PR #86 deploys orchestration, scoring, verdict and AgenticOps as separate services. A local Compose
  run used two gateways and two orchestration processes. One of two concurrent approvals returned
  HTTP 409 and both gateways returned the identical result and three-entry trace. GitHub Actions
  now runs the same check and builds and scans all ten application images.

## Current integration work

- Bilal's issue #102 adds U8 Challenge buttons to scored claims. The gateway checks the persisted
  claim and cited snippets through M12, stores the defend/remove result through M3, and displays
  the saved review after refresh. M11's verdict remains unchanged until a new engine evaluation.
  The full 140-test Python suite, ten browser components, Ruff, mypy, schema export and Compose
  configuration passed. In isolated Compose, an authenticated challenge returned `remove` for a
  claim with one citation, and its review survived an M3 restart in PostgreSQL. Hosted CI and
  Hanan review remain pending. The feature branch is `feat/bilal/claim-challenge`.
- Hanan's issue #100 adds U9 owned history and two-idea comparison on branch
  `feat/hanan/idea-history-compare`. Authenticated Discover and Validate runs are saved under the
  profile owner. The history endpoint returns only that owner's persisted runs. The comparison
  endpoint accepts distinct completed idea IDs, and the browser renders both verdict cards with
  all six cited dimensions. Local PostgreSQL-backed API tests, the Python suite, Ruff, mypy, and
  frontend checks passed. Hosted CI and Bilal review are pending.
- Hanan's issue #98 adds U7 revision of a completed, owned Validate run. The backend creates
  one durable child version under concurrent requests and recomputes retrieval, scoring, and M11.
  The UI offers a revised idea and version history. A local Compose run with PostgreSQL returned
  two linked versions, preserved the original idea ID, and kept the evidence-limited verdict.
  Concurrent revisions through PostgreSQL returned 202 and 409; unauthenticated history returned
  401. Hosted PR checks are pending.
- Bilal's issue #65 connects the Jenkins release to the published SHA-tagged images. A local
  registry and Kind cluster verified ten published images, eleven application deployments, an
  unchanged provisioned Secret, and the gateway smoke. An injected smoke failure restored the
  previous gateway pod template, then the full smoke passed again. The Jenkins Declarative
  linter accepted the pipeline. Hosted Jenkins post-merge and nightly evidence is pending.
- Bilal's issue #29 separates the M5 public-network process from M4 collection. In a local
  Kind cluster with Calico, M5 reached public HTTPS and the M4 connection timed out after DNS
  resolved. A Job created from the CronJob wrote seven cards to the bound corpus PVC, and the M5
  deployment recovered after a deliberately failed image rollout. See `docs/evidence/M5_EGRESS_2026-12-02.md`.
- Hanan's issue #94 covers the Validate clarification flow. The API tests cover vague and specific
  inputs, stored answers, and the deep-search approval requirement. The live browser paused a vague
  idea before retrieval, then submitted both fields and displayed the resulting verdict.
- Hanan's issue #80 now covers queued runs, live activity and spend, SSE reconnect with event IDs,
  and approval updates. A regression holds retrieval open while the second run repository reads
  the saved tool-start event. The Compose smoke also follows one replica while approving on another.
  The browser showed $0.00 spent before approval and displayed retrieval, scoring and verdict tool
  starts after approval. AgenticOps reads only the stored trace to keep reads independent of new
  request fields.
- Hanan's issue #91 covers Discover ranking and per-candidate verdict details. Regression tests
  show that a later strong hypothesis outranks an earlier weak one, tied results remain stable,
  and opening each card displays its own evidence. Live events remain unverified.
- Hanan's issue #88 covers the gateway's goal-specific verdict weights, deduplicated evidence
  coverage, and insufficient-evidence explanation. The feature branch targets the integrated
  candidate pending the `dev` merge sequence.
- GitHub Actions run 46727291091 passed all nine jobs for PR #89 at `417852b`. The follow-up on the
  same branch adds the U6/U10 verdict card and abstention view. Local checks covered 115 Python
  tests, Ruff, mypy, frontend lint and types, four frontend component tests and a Vite production
  build using `--configLoader native`. The default Vite config loader hit a Windows sandbox access
  restriction. The hosted result at `417852b` covers the gateway changes only.
- On 2026-12-02, `dev` was created at `2de1b3d` from `main`. The root drafts #78 and #79 were
  retargeted to `dev`, and dependent drafts #86 and #87 retain their existing bases. The proposed
  rules now cover both long-lived branches. The owner received HTTP 403 applying the ruleset,
  and GitHub readback reported both branches unprotected. No merges or approvals were recorded.
- Bilal's PR #87 (`ci/bilal/frontend-quality-gate`) adds the hosted frontend gate for issue #82.
  The `check:web` command runs lint, strict JavaScript type checking, interaction tests, and the
  production build. GitHub Actions also runs the npm dependency audit. The repository's proposed
  ruleset lists fourteen quality checks, including ten image scans and the replica test. Run 46584378631 passed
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

## Next executable steps

1. Obtain Hanan review for consolidated Bilal PR #79 and correct GitHub default/protected main.
2. Obtain Bilal review for Hanan PR #78 and keep any Hanan-owned follow-up work on the Hanan account.
3. Run PostgreSQL/Redis integration and collect frontend evidence for M2.
4. Collect live Bilal Jenkins scan/deploy/nightly/rollback evidence and Kubernetes/CNI evidence.
5. Enable GitHub Pro or make the repository public, then configure protected-main checks before merging feature work.
