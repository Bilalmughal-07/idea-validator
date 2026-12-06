# Progress

## Architecture remediation, 2026-12-05

- Draft PR #114 links issue #113 and depends on PR #112. Implemented explicit
  staging contexts, actual-workload M5 probes, all-module inventory checks,
  journaled rollback, deferred schedule activation and bounded HPA load checks.
- Full regression passed 175 tests; latest platform checks passed 32, Ruff and
  mypy passed. At b9477c7, hosted quality, frontend-quality and core-quality passed.
- All ten rebuilt images passed the configured Trivy vulnerability/secret scan.
  Fixed six earlier gateway OpenSSL findings through refreshed OS packages.
- Public repository and effective main/dev protection are verified. Old plan/quota
  blockers below are historical and superseded by this readback.
- Calico was installed in an independent cluster. Docker restarts interrupted
  deployment; journal recovery later succeeded. Subsequent API/TLS timeouts block
  current workload, automatic scheduling and staging acceptance evidence. Hosted
  Jenkins/registry credentials and final reviews remain pending.

## Live architecture acceptance, 2026-12-05

- Docker now reports 8.33 billion bytes and four CPUs. The isolated Calico cluster
  deployed all application workloads and seeded the audited 1,500-card/three-source
  corpus into the PVC.
- Live M5-only network policy passed: collection and gateway public access were
  blocked, tool-gateway public access returned 200, and DNS/internal access passed.
- Inventory and smoke passed. Controlled rollback rejected a bad gateway image,
  restored the previous revision and passed smoke. HPA load observed 2 -> 3 -> 4 -> 5
  replicas, captured 25 samples and deleted the temporary load Job.
- A real automatic retrieval CronJob completed with `succeeded=1`, logged 20/20 and
  `quality_gate=True`; the original schedule was restored suspended after the test.
- Hosted Jenkins/registry publication, hosted failure exercises, trusted kubelet-CA
  configuration, latest PR review and final human evidence remain pending.

## Acceptance remediation, 2026-12-04

- A genuine bounded refresh produced 1,500 cards from Hacker News, GitHub, and Dev.to.
  The exact snapshot hash is recorded in `docs/evidence/RETRIEVAL_ACCEPTANCE_2026-12-04.json`;
  the corpus audit passed all hard checks.
- Retrieval quality was repaired rather than waived: candidate indexing now includes title and
  summary content, top-k selection covers distinct query terms, common inflections are normalized,
  and returned evidence includes the normalized searchable text. The refreshed real-corpus gate
  now passes 20/20 with citation coverage 1.0. Full regression is 163 tests passed, Ruff and mypy
  passed.
- Docker Desktop Engine 29.9.3 built all 11 application images with `docker compose build`.
- Live Kubernetes verification passed. The controlled rollback passed, and a real load test observed
  gateway HPA scale-out from 2 to 4 and then 5 replicas. Evidence is in `docs/evidence/`.
- Live NetworkPolicy denial remains failed because the active `kindnet` CNI permits non-collection
  public HTTPS. The failure is preserved in `network-policy-live-2026-12-04.json`.
- Structural Jenkins, Docker, delivery, and scheduled-evaluation contracts pass. Hosted Jenkins,
  registry publication, Trivy execution, and a current live nightly CronJob remain unverified.
- The suspended retrieval CronJob was updated to the current local CI image and verified with a
  one-off PVC-backed Job: the refreshed snapshot produced 20/20 and `quality_gate=True`. Automatic
  nightly scheduling remains intentionally unverified while the CronJob is suspended.

## Current readback, 2026-12-04

- The implementation stack is integrated into `dev` at `2b9e345`. The merged implementation PRs include Bilal's platform/data slices and Hanan's core/product slices; PR #106 is a closed red duplicate.
- The only currently open PR is documentation PR #109, created from Hanan's authorized account on `docs/bilal/remaining-work-plan`, assigned to Bilal, and linked to issue #108. It documents BILAL-01 through BILAL-16.
- Bilal's implemented areas include M4/M5 collection policy, M6/M6i ingestion and retrieval, M7 trends, M8 debate, M12 guardrails, and M14 delivery/Kubernetes foundations. Local and structural evidence exists; live Jenkins, registry, staging, Kubernetes CNI, metrics-server, rollout/rollback, and branch-protection evidence remain pending.
- Hanan's implemented areas include M1/M2 core services, M3 orchestration, M9 scoring, M11 verdict logic, M13 observability, and the merged U2-U10 feature slices. M10/M10t fine-tuning, hand-checked labels, model comparison, and final evaluation evidence remain pending.
- Quantitative evidence already recorded includes three public sources, 1,500 cards, 20 retrieval queries, deterministic retrieval/index artifacts, Docker/PR quality checks, and structural platform verifiers. These do not replace live runtime evidence where the requirements explicitly require it.
- BILAL-02 now has local Actions safeguards: superseded PR/ref runs are cancelled, a manual recovery trigger is available after quota reset, and Python dependency downloads are cached. No hosted verification is claimed while the account remains at 2,000/2,000 included minutes.
- BILAL-03/BILAL-04 now enforce publication and fetch dates, deterministic snapshot manifests, stable inventory/hash checks, secret-free schema checks, sanitizer checks, and bounded retry/backoff. A live seven-card probe covered Hacker News, GitHub, and Dev.to successfully; the 1,500-card refresh remains pending because the long run was terminated before writing an artifact.
- BILAL-05/BILAL-06 now bind index/trend reports to snapshot hashes, validate stable IDs and citation metadata, compare retrieval results against the committed baseline without overwriting it, and expose actual date/tag coverage. The deterministic fixture passed 20/20; the legacy live snapshot passed 6/20 retrieval cases and has 80.13% publication-date coverage, so final RAG acceptance remains pending.
- BILAL-07/BILAL-08 hardened server-side debate/guardrail enforcement and added a static verifier for all six Docker images. Duplicate debate evidence, prompt-injection statements, oversized evidence, and non-finite approval costs are rejected; GitHub Actions now tags images with the commit SHA; `docker compose build --parallel` built all six images with Docker Engine 29.9.3. Local Trivy and hosted scan evidence remain pending.
- BILAL-09/BILAL-10 now have explicit Verdict Engine/retrieval CI gates, JUnit/evaluation artifact uploads, Jenkins full-SHA validation, registry-tagged staging deployment, rollback, smoke testing, and always-archived evidence. Structural checks pass; hosted GitHub/Jenkins runs remain pending Actions quota and external registry/cluster access.
- BILAL-11/BILAL-12 add Jenkins `FAILURE_MODE` exercises for scan, deploy, and smoke failures with all-service rollback, plus manifest/baseline/PVC checks for the collection-refresh and retrieval-evaluation CronJobs. The real local retrieval gate passed 20/20; live Jenkins failure and Kubernetes nightly runs remain pending.
- BILAL-14 adds fail-closed live NetworkPolicy probes and Jenkins staging integration. The current kindnet cluster passed internal retrieval access and collection public HTTPS, but non-collection public HTTPS also succeeded; CNI enforcement therefore remains unverified and a NetworkPolicy-capable CNI is required.
- BILAL-13 live local Kubernetes evidence now passes: namespace, seven deployments, PostgreSQL StatefulSet, services/endpoints, PVCs, HPA, NetworkPolicies, CronJobs, Jobs, ConfigMap/Secret metadata, gateway logs and rollout status were read back successfully. Jenkins-hosted evidence remains pending.
- BILAL-15 live local evidence now confirms metrics-server HPA status, a rejected absent-image rollout, successful `kubectl rollout undo`, recovered rollout and post-rollback gateway smoke. The run did not produce a scale-out event under low load, and hosted Jenkins/screenshots remain pending.
- BILAL-16 now provides a Markdown/JSON final audit package linking the repository evidence, local commands, contribution integrity records, known failures and every remaining release blocker. It deliberately keeps the release status not submission-ready.
- The remaining local acceptance attempt produced a separate 455-card/two-source snapshot and failed closed at the required corpus gate; the partial retrieval run was 5/20. A bounded HPA observation path is implemented and recorded four healthy samples without scale-out.
- Current blockers are exhausted GitHub Actions minutes, unavailable private-repository branch protection, missing hosted Jenkins/registry/cluster access, and pending human roll-number/signature confirmation.

## M6 retrieval recovery

- During browser verification of Hanan's verdict card, a query with no matching tokens received
  five sources and a Pivot verdict. The data path reproduced the same hits with zero lexical
  scores. Bilal's separate retrieval follow-up for #50 rejects hash-only matches. The same browser
  query now shows the gateway's abstention reason with zero scores.
- The retrieval follow-up passed 112 local Python tests, Ruff, mypy, all 20 retrieval gate cases,
  and the Compose smoke test. Hanan's separate verdict-card commit `e30f650` passed nine hosted
  checks and displayed a Pivot verdict with four gates and six cited scores in the browser.

## Core and platform integration

- Hanan's orchestration, scoring, and remote scorer adapter are included with the Bilal platform on
  the isolated integration branch for issue #7. The initial combined Python suite passed 103 tests.
- The gateway image now includes AgenticOps and the UI. Compose and Kubernetes supply the profile
  and retrieval addresses used by the gateway.
- Local Compose built the gateway, profile and retrieval images and started those services with
  PostgreSQL and Redis. The gateway smoke test loaded the UI, registered and logged in, saved and
  fetched a profile, paused a deep search for approval, then produced a six-dimension verdict
  using five retrieved evidence items. The run recorded seven trace entries and returned
  `INSUFFICIENT_EVIDENCE`. This verifies the local gateway path with the existing corpus.
- The combined branch also passed Ruff, mypy, the 20-case retrieval gate, frontend lint and
  interaction tests, the Vite build, and an npm audit with zero reported vulnerabilities.
- GitHub Actions run 46582932770 passed the Python quality job and all six image build and scan
  jobs for integration revision `d167aa2` on draft PR #86. The frontend profile regression was
  found after that run and has its own local interaction test.

## Earlier GitHub readback

- `main` is the repository default branch. The private-repository branch-protection request is
  blocked by GitHub's Pro-plan requirement; no protected-main claim is made.
- The consolidated open issue set is 19 Bilal phase issues, Hanan core issue #7, and baseline issue
  #1. Superseded issue records are closed.
- Hanan PR #78 is open as a draft from `ranahananshafique` on `phase-3-m2-implementation`, with
  Bilal requested as reviewer. Bilal PR #79 is open as a draft from `Bilalmughal-07` on
  `workflow-github-state`, with Hanan requested as reviewer.
- Earlier Bilal PRs #14, #18, #21, #25, #28, #31, #34, #37, #40, #43, #46, #49, #52, #55, #58,
  #61, #64, #67, #70 and #73 were restored to open draft state after the consolidation pass; their
  implementation commits remain reachable from the consolidated branch. No PR has been approved or merged.

## Historical verified records

- Source PDFs read: 6 + 8 pages.
- Source PDFs rendered and visually inspected: all pages.
- GitHub repository access and empty state verified.
- Requirement categories, user capabilities, module boundaries, quantitative minimums and verdict
  rules captured in the analysis and traceability matrix.
- Phase 1 branch implements strict Pydantic contracts, JSON Schema snapshots, a FastAPI gateway
  lifecycle skeleton and a pinned non-root Docker image.
- Phase 2 branch implements auth/profile persistence, a PostgreSQL migration reference, Redis-ready
  versioned cache keys, metrics, and a pinned non-root profile image.
- Verification passed: 15 pytest tests, Ruff, mypy, schema export, documentation verification, profile
  image build and container smoke test for auth/profile/health/readiness/metrics.
- Hanan core issue #7 is open and assigned to Hanan; superseded issues #9 and #10 and the mismatched
  PR #8 were closed. Hanan PR #78 is authored by `ranahananshafique`.
- Bilal issues #11, #12 and #13 are open and assigned to Bilal; draft PR #14 is open from Bilal with
  Hanan review requested.
- Bilal issues #15, #16 and #17 are open and assigned to Bilal; draft PR #18 is open from Bilal with
  Hanan review requested.
- Bilal issues #19 and #20 are open and assigned to Bilal; draft PR #21 is open from Bilal with
  Hanan review requested.
- Bilal issues #22, #23 and #24 are open and assigned to Bilal; draft PR #25 is open from Bilal
  with Hanan review requested.
- Platform foundation verification passed: 45 pytest tests, Ruff, mypy, documentation verification,
  Compose config parsing and Kubernetes client dry-run. Live CI, image scanning, Jenkins, CNI
  enforcement and cluster evidence remain unverified.
- Bilal issues #26 and #27 are open and assigned to Bilal; draft PR #28 is open from Bilal with
  Hanan review requested. The delivery slice adds the Trivy CI gate and Jenkins delivery, nightly,
  smoke and rollback pipeline.
- Delivery verification passed: 46 pytest tests, Ruff, fresh non-incremental mypy, schema export and
  documentation verification. Live Trivy, Jenkins, registry, cluster, nightly and rollback evidence
  remain unverified.
- Bilal issues #29 and #30 are open and assigned to Bilal; draft PR #31 is open from Bilal with
  Hanan review requested. It adds the gateway HPA, rolling-update policy, and credential-free
  Kubernetes evidence report.
- Kubernetes operations verification passed: 47 pytest tests, Ruff, fresh non-incremental mypy,
  documentation verification, and manifest-only cluster evidence. Local kubectl is blocked by the
  protected kubeconfig; live metrics-server, CNI, rollout, and rollback evidence remain unverified.
- Bilal issues #32 and #33 are open and assigned to Bilal; draft PR #34 is open from Bilal with
  Hanan review requested. The live corpus run produced 1,500 cards from Hacker News, GitHub, and
  Dev.to; the audit passed count, source coverage, uniqueness, provenance, stable IDs, and text checks.
  The raw snapshot remains ignored locally for submission archiving.
- Bilal issues #35 and #36 are open and assigned to Bilal; draft PR #37 is open from Bilal with
  Hanan review requested. The retrieval index rebuild produced 1,526 chunks, 6,256 keyword terms,
  and 1,526 deterministic vectors with zero duplicate cards; the 20-query quality gate remains passing.
- Bilal issues #38 and #39 are open and assigned to Bilal; draft PR #40 is open from Bilal with
  Hanan review requested. The branch adds collection/evaluation CronJobs and a PVC; 26-manifest
  evidence and scheduled-command container smoke checks pass, while live CronJob/PVC/cluster evidence
  remains unverified.
- Bilal issues #41 and #42 are open and assigned to Bilal; draft PR #43 is open from Bilal with
  Hanan review requested. The branch adds the public API terms/robots record and secret-free run
  metrics; a live bounded three-source probe passed, while scheduled metrics and live NetworkPolicy
  evidence remain unverified.
- Bilal issues #44 and #45 are open and assigned to Bilal; draft PR #46 is open from Bilal with
  Hanan review requested. The corpus-backed M7 report rebuilt 1,500 cards with deterministic tags
  and monthly classifications; its November timestamp concentration is recorded as a limitation.
- Bilal issues #47 and #48 are open and assigned to Bilal; draft PR #49 is open from Bilal with
  Hanan review requested. The collection service now has an explicitly approved, bounded on-demand
  run endpoint, secret-free run metrics, and corpus PVC wiring in Compose and Kubernetes.
  Verification passed: 57 pytest tests, Ruff, mypy, docs, manifest audit, and the collection image
  smoke test. Live Kubernetes and production source-run evidence remain unverified.
- Bilal issues #50 and #51 are open and assigned to Bilal; draft PR #52 is open from Bilal with
  Hanan review requested. The retrieval service now loads the shared corpus, exposes bounded search
  and index-status contracts, returns citations, and fails closed for missing or invalid snapshots.
  Verification passed: 60 pytest tests, Ruff, mypy, docs, manifest audit, Compose config, retrieval
  image build, and container-backed search over the 1,500-card snapshot.
- Bilal issues #53 and #54 are open and assigned to Bilal; draft PR #55 is open from Bilal with
  Hanan review requested. The guardrails service now exposes typed claim-check and approval APIs.
  Verification passed: 65 pytest tests, Ruff, mypy, docs, manifest audit, Compose config, guardrails
  image build, and container-backed claim/approval calls.
- Bilal issues #56 and #57 are open and assigned to Bilal; draft PR #58 is open from Bilal with
  Hanan review requested. The agents service now exposes bounded debate and replay APIs with stable
  digests. Verification passed: 68 pytest tests, Ruff, mypy, docs, manifest audit, Compose config,
  agents image build, and container-backed debate/replay calls.
- Bilal issues #59 and #60 are open and assigned to Bilal; draft PR #61 is open from Bilal with
  Hanan review requested. The collection service now exposes policy-bound fetch and safe fetch
  metrics. Verification passed: 72 pytest tests, Ruff, mypy, docs, manifest audit, Compose config,
  collection image build, transport-isolation, cache/rate-limit/sanitizer, and container boundary checks.
- Bilal issues #62 and #63 are open and assigned to Bilal; draft PR #64 is open from Bilal with
  Hanan review requested. The guardrails service now exposes evidence-backed challenge outcomes and
  bounded verdict adjustments. Verification passed: 73 pytest tests, Ruff, mypy, docs, manifest audit,
  Compose config, shared-schema guardrails image build, and container-backed challenge checks.
- Bilal issues #65 and #66 are open and assigned to Bilal; draft PR #67 is open from Bilal with
  Hanan review requested. The repository now has a structural CI/CD verifier enforced in Actions and
  Jenkins, a Make target, and explicit delivery evidence. Verification passed: 74 pytest tests,
  Ruff, mypy, docs, manifest audit, Compose config, and all 15 delivery-contract checks; live runners,
  registry, and Kubernetes execution remain unverified.
- Bilal issues #68 and #69 are open and assigned to Bilal; draft PR #70 is open from Bilal with
  Hanan review requested. The branch adds a manifest-only NetworkPolicy scope verifier, CI/Jenkins/
  Make integration, a platform regression test, and JSON/Markdown evidence. Verification passed:
  75 pytest tests, Ruff, mypy, docs, manifest audit, delivery contract, NetworkPolicy scope, and
  Compose config; live CNI enforcement remains unverified.
- Bilal issues #71 and #72 are open and assigned to Bilal; draft PR #73 is open from Bilal with
  Hanan review requested. The branch adds a manifest-only HPA and rollout-policy verifier,
  CI/Jenkins/Make integration, a platform regression test, and JSON/Markdown evidence. Verification
  passed: 76 pytest tests, Ruff, mypy, docs, manifest audit, delivery contract, NetworkPolicy scope,
  rollout-policy scope, and Compose config; live metrics-server and rollout/rollback evidence remain
  unverified.
- Bilal workflow issue #74 is the retained issue for the repository-state phase; draft PR #79 is
  open from Bilal with Hanan review requested. The PR records the current GitHub branch/protection
  state and resolves the intentional conflict in `harness/VERIFICATION_MATRIX.md`; protected-main
  administration remains unverified.
- Hanan core issue #7 is tracked by draft PR #78, authored by `ranahananshafique` with Bilal
  requested as reviewer. The current Hanan branch passed 40 tests, Ruff and documentation
  verification; peer review and merge remain pending.

## Workflow consolidation

- The open issue set now contains 19 Bilal phase issues, one Hanan core phase issue (#7), and one
  unassigned baseline issue (#1). Superseded issue records were closed; no replacement issues were
  created.

## Historical in-progress snapshot

- Hanan's M3 orchestration, M9 parallel scoring, M13 AgenticOps and M10 starter dataset are now
  implemented in the phase branch but remain unverified against runtime acceptance gates. Bilal's
  collection, retrieval, guardrail and platform slices have structural/container evidence, but
  live Kubernetes/CNI, CI/Jenkins/registry and gateway integration evidence remains.

## Current pending acceptance work

- Complete BILAL-02 through BILAL-16 in `docs/planning/TASK_BACKLOG.md`, with one issue, branch,
  verification run, evidence record, and status update per task.
- Complete M10/M10t dataset, fine-tuning, model comparison, human-labelled evaluation and confusion
  matrices.
- Capture live Jenkins, registry, staging, nightly, Kubernetes, NetworkPolicy, HPA, rollout and
  rollback evidence.
- Enable branch protection when the repository plan permits it and complete the final report,
  screenshots, signed contribution table and submission audit.
