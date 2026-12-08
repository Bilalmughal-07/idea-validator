# AI Usage Log

Hosted comparison update, 2026-12-06: Codex verified Groq's official free-plan documentation,
prepared a direct API comparison runner, and ran eight focused tests plus Ruff and mypy checks.
The runner uses the same held-out inputs as the local comparison, preserves raw responses/usage,
and reads credentials from the environment or ignored `.env`. After Hanan saved a key, Codex
switched the runner to HTTPX to resolve Cloudflare error 1010, executed 60 hosted cases, and
verified all 180 paired responses. The evidence records weak-label provenance, metric
limitations, and the different output-token budgets.

This log is updated for every meaningful AI-assisted contribution. It records what was requested,
what the members changed, and why.

On 2026-12-05, Codex implemented issue #113's platform architecture corrections on
Bilal's branch: consistent staging contexts, M5-only workload probes, cluster inventory
checks, HPA load/cleanup, deployment and CronJob recovery, nightly promotion gates,
Calico bootstrap and an execution runbook. Codex ran the tests and runtime checks
recorded in the architecture evidence; human review and hosted runs are tracked separately.

The same session rebuilt and scanned all ten application images, fixed six earlier
OpenSSL findings by refreshing OS packages, preserved before/after Trivy reports,
and verified public-repository branch rules and hosted workflow results. Codex also
documented Jenkins setup locations after the user reported no known URL or credential
IDs. Docker/API failures prevented current staging acceptance; no human inspection,
registry publication or successful hosted Jenkins execution is claimed.

After the user applied the WSL2 resource limit, Codex resumed the isolated Calico
cluster and verified M5-only public egress, complete inventory, smoke, rollback,
automatic PVC-backed retrieval and HPA scale-out. The local HPA run used the
disposable-kind `--kubelet-insecure-tls` compatibility option because the node CA
was not available to metrics-server; hosted staging still requires trusted kubelet
certificates. No hosted Jenkins or human review was fabricated.

On 2026-12-02, Codex diagnosed and fixed the M6 hashed-vector collision found in a live browser
check. Codex ran the API regression, retrieval gate, and before/after browser check. Member review
is pending. The fix prevents an unrelated source from being counted as decision evidence.

| Date | Tool | What was requested | What was changed/verified by members | Why |
|---|---|---|---|---|
| 2026-12-01 | Codex | Read the master prompt and both authoritative PDFs; establish requirements and harness | Requirements, plans, matrix and harness drafted; PDF pages rendered and visually inspected; GitHub empty state verified | Create a persistent, evidence-based baseline before implementation |
| 2026-12-03 | Codex | Approve Hanan's open PRs from Bilal's GitHub account | Bilal requested the approvals. Codex checked the PR changes and hosted results, posted eight AI-assisted approvals under Bilal's account, and verified two existing approvals on unchanged commits. | Record accurate GitHub review evidence for all ten open PRs |
| 2026-12-03 | Codex | Continue the dependency-ordered dev merge | Reconciled PR #73 with Bilal-authored commit `465bb26` and 14 passing checks; merged Hanan PR #86 as `69c9b3a` after current Bilal approval; reconciled Hanan PR #83 as `7b17475` with 20 passing checks; reconciled Bilal PR #87 as `4db730f` with 21 passing checks. Fresh opposite-member reviews were requested for #73, #83 and #87; no stale approval was reused. | Preserve authorship, review freshness and green-CI evidence while advancing dev |
| 2026-12-03 | Codex | Finish final-head reconciliation after #73 merged | Merged #73 as `2153d24`; reconciled Hanan PR #83 as `be008ba` and Bilal PR #87 as `d2d6504` with corrected Bilal authorship. Final hosted checks passed; fresh opposite-member approvals were requested again because earlier approvals no longer matched these heads. | Keep merge evidence and authorship accurate after the integration branch advanced |
| 2026-12-03 | Codex | Merge the frontend gate and finish PR #87 integration | Merged Hanan PR #83 as `8909313`; reconciled Bilal PR #87 with final Bilal-authored commit `0679700`; all hosted checks passed. Hanan review was requested for `0679700`, but GitHub still shows only the prior approval for `d2d6504`. | Preserve exact-head review evidence before the final dev merge |
| 2026-12-03 | Codex | Complete PR #87 merge gate | Verified fresh Hanan approval on Bilal head `0679700`, confirmed green hosted checks and mergeability, and merged PR #87 into `dev` as `181b4df`. | Complete the frontend quality-gate integration with exact-head review evidence |
| 2026-12-03 | Codex | Prepare the remaining stacked merge sequence | Confirmed PR #89 was already merged into its old stacked branch; retargeted PR #90 to `dev`, created Bilal-authored reconciliation `347ee47`, and verified all hosted checks passed. Fresh Hanan approval for `347ee47` remains pending. | Preserve stacked implementation history and exact-head review evidence |
| 2026-12-03 | Codex | Update the repository process instructions at the owner’s request | Added a narrowly scoped owner-verified practice-mode waiver. Any waived merge must be recorded as an owner waiver, not as peer review or another member’s approval; genuine cross-member review remains required for assessment, production and final-evidence claims. | Document the authorized practice workflow without fabricating contribution evidence |
| 2026-12-03 | Codex | Complete the remaining dependency-ordered merges into `dev` | Merged PRs #90, #92, #93, #95, #96, #97, #99, #101, #103 and #107 after exact-head opposite-member approvals and successful hosted checks; PR #92's transient Trivy HTTP 429 was rerun and passed. Final GitHub readback found no open PRs and `dev` at `2b9e345`. | Integrate reviewed work while preserving authorship, review freshness, CI evidence and the remaining acceptance blockers |
| 2026-12-03 | Codex | Decompose the remaining Bilal-owned work | Added BILAL-01 through BILAL-16 to the executable backlog, covering data/RAG reproducibility, security, Docker/Actions, Jenkins, Kubernetes, NetworkPolicy, rollout/rollback, and final evidence. | Turn the remaining acceptance gaps into issue-sized, evidence-driven tasks without duplicating merged implementation |
| 2026-12-03 | Codex | Reconcile current project records for BILAL-01 | Updated progress, verification matrix, contribution table, project state and session handoff to distinguish merged implementation, historical records, live-evidence gaps, and current blockers. | Keep project status and contribution evidence accurate before starting the remaining verification tasks |
| 2026-12-03 | Codex | Implement BILAL-02 Actions quota recovery locally | Added workflow-level cancellation for superseded PR/ref runs, a manual dispatch trigger for recovery after reset, pip caching, and an evidence/failure-log record. No hosted run, push, PR, approval, or quota bypass was claimed. | Reduce avoidable Actions consumption while preserving every mandatory quality gate and recording the external billing blocker honestly |
| 2026-12-03 | Codex | Implement BILAL-03 corpus reproducibility and BILAL-04 source-policy verification | Added deterministic snapshot ordering, a SHA-256/count/source manifest, strict date/sanitization/secret-field audit checks, GitHub creation-date capture, and bounded retry/backoff for connectors and the M5 fetch boundary. A live seven-card, three-source probe passed; the separate 1,500-card refresh did not finish and is not claimed. | Close code-level data/policy gaps while preserving honest boundaries around live corpus evidence |
| 2026-12-03 | Codex | Implement BILAL-05 retrieval-quality and BILAL-06 trend-evidence controls | Added snapshot-bound index quality manifests, committed-baseline comparison without baseline overwrite, actual-snapshot evaluation mode, trend hash/date/tag coverage metadata, and tests for filters, citations, collision rejection, classifications and gate regressions. Fixture evaluation passed 20/20; the legacy snapshot passed 6/20 and remains below the baseline. | Make retrieval/trend evidence reproducible and fail closed on real quality regressions |
| 2026-12-03 | Codex | Implement BILAL-07 guardrail runtime hardening and BILAL-08 Docker verification | Deduplicated independent debate evidence, enforced the input rail on candidate statements, sanitized and bounded cited evidence, rejected non-finite approval costs, added static six-image Docker contract checks, changed Actions image tags from `:ci` to `${{ github.sha }}`, and later built all six images locally with Docker Engine 29.9.3. Trivy was not installed locally, so no scan result is claimed. | Close security and image-contract gaps without bypassing runtime or scan evidence |
| 2026-12-03 | Codex | Implement BILAL-09 GitHub Actions verification and BILAL-10 Jenkins happy-path readiness | Added explicit Verdict Engine and retrieval gates, JUnit/evaluation evidence output, always-uploaded GitHub artifacts, Jenkins full-SHA validation, registry-tagged deployment image updates, and always-archived Jenkins evidence. Structural validators and platform tests pass; hosted GitHub/Jenkins execution is not claimed because Actions quota and external Jenkins/registry/cluster access remain unavailable. | Make CI/CD acceptance observable and fail closed without fabricating hosted evidence |
| 2026-12-03 | Codex | Implement BILAL-11 Jenkins failure gates and BILAL-12 nightly evaluation contracts | Added controlled scan/deploy/smoke failure modes that stop promotion, all-service rollback on staging failure, a PVC/baseline/schedule verifier for both CronJobs, and nightly report artifacts. Negative contract tests and structural checks pass; live Jenkins failure and Kubernetes scheduled runs remain unclaimed. | Prove failure behavior in code and preserve honest boundaries around unavailable hosted runtime evidence |
| 2026-12-03 | Codex | Continue BILAL-12 and implement BILAL-14 runtime probes | Added `--run-local` execution to the scheduled-evaluation verifier; the real retrieval gate passed 20/20. Added fail-closed live NetworkPolicy probes and wired them into Jenkins staging verification. The available kindnet cluster allowed internal traffic and collection HTTPS but incorrectly allowed non-collection public HTTPS; no success claim was made. | Expose the actual runtime boundary and preserve the CNI failure as engineering evidence |
| 2026-12-04 | Codex | Implement BILAL-13 Kubernetes runtime evidence and BILAL-15 rollout/rollback verification | Extended live cluster readback to workloads, storage, scheduled jobs, configuration metadata and logs; added Jenkins runtime and opt-in rollback stages; added HPA/rollout/rollback verifier support. Local cluster readback passed, metrics-server was available, the controlled bad rollout was rejected, `kubectl rollout undo` recovered the service, and post-rollback smoke passed. No hosted Jenkins, screenshot, or HPA scale-out claim was made. | Make runtime acceptance executable and preserve the remaining external evidence boundaries |
| 2026-12-04 | Codex | Implement BILAL-16 final evidence package | Added a linked Markdown/JSON final audit covering requirements, local verification, CI/CD, Docker, Kubernetes, NetworkPolicy, RAG, M10, GitHub collaboration, contribution integrity, known failures and release blockers. The audit deliberately leaves unresolved requirements pending and records the exact evidence needed for final submission. | Produce a submission-ready evidence index without fabricating hosted, human, screenshot or training evidence |
| 2026-12-04 | Codex | Implement remaining local acceptance paths | Added a total-runtime bound and source-balancing cap to corpus collection, retried the 1,500-card refresh into a separate snapshot, audited its real 455-card/two-source result, and ran the partial retrieval gate (5/20). Added read-only HPA observation with archived samples; four live samples showed metrics-server availability but no scale-out. Hosted CI, Jenkins, CNI and human-evidence work remains external. | Make the remaining local checks reproducible and fail closed on incomplete data or absent scale-out evidence |
| 2026-12-06 | Codex | Extend Bilal staging acceptance evidence | Added a Jenkins controller image recipe and pipeline archives for registry, exact deployment tags, runtime digests and all-app egress probes. Verified 32 platform tests, installed Calico and metrics-server, and published ten SHA images to the local registry. The fresh deployment stopped at a TLS timeout while Windows reported zero free bytes. | Distinguish the earlier Calico/HPA results, current local registry proof, and pending Jenkins execution |
| 2026-12-06 | Codex | Verify the recovered staging deployment | Confirmed the live inventory, ran Calico egress probes from all eleven applications, measured actual HPA growth from two to five replicas, and captured a browser screenshot of the verifier results. Added the Timestamper plugin after the local Jenkins validator flagged it as missing. | Archive the observed staging results and fix a local Jenkins setup dependency |
| 2026-12-06 | Codex | Run Jenkins staging acceptance and capture the submission screenshots | Fixed pipeline SHA and rollback state, cleared stale artifacts between builds, verified the local staging success and three controlled failure paths, and captured original GitHub, Jenkins and application pages plus screenshots of captured runtime reports. | Preserve genuine delivery evidence and caption each image with its source and result |
# Submission summary

The team used AI to explain concepts, audit the implementation against the project PDFs,
and help collect, organise, and caption evidence. The team reviewed AI output before
adopting it, checked technical suggestions against the repository and requirements,
and used actual test runs, logs, and runtime captures as evidence.

| Date | Tool | Request | Team verification or change | Why |
|---|---|---|---|---|
| 2026-12-06 | Codex | Explain Jenkins, Kubernetes isolation, and verdict and model evaluation | Checked the explanation against the PDFs, Jenkinsfile, and live staging setup | Keep the architecture and delivery description accurate |
| 2026-12-06 | Codex | Audit the merged dev branch and map the remaining gaps | Checked findings against code, CI outcomes, and deployment records before prioritising work | Distinguish implemented features from runtime and submission evidence |
| 2026-12-06 | Codex | Assemble evaluation results, screenshots, and report text | Preserved actual run outcomes, commit references, and image provenance. Hanan verified the 60 M10 scoring drafts | Make the evidence reproducible and keep human reviews attributable |

## Later local rehearsal

Codex read the supplied rubric, checked it against the repository and archived runs, and helped
implement the workspace and verification fixes documented in `docs/evidence/RUBRIC_WALKTHROUGH.md`.
Verification included Python and frontend tests, a local Docker run, and read-only Kubernetes
checks. This entry records AI-assisted work and executed checks. The rehearsal is local and separate
from the earlier submitted artifacts.
