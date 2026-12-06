# Architecture remediation evidence, 2026-12-05

Issue #113; draft PR #114; dependency PR #112. Implementation is on
`fix/bilal/staging-architecture`. This is an intermediate evidence record, not a
release approval or a claim that the whole project is complete.

## Executed checks

- Full Python regression: 175 passed. Latest platform rerun: 32 passed in 13.82s.
- Ruff and mypy passed. Real refreshed-corpus retrieval: 20/20.
- Docker Compose built all eleven application service images. Ten distinct service
  images cover the deployments; tool-gateway uses the collection implementation.
- Hosted commit `b9477c754e46ce77b329043a855079118ade5231`:
  [quality #196](https://github.com/Bilalmughal-07/idea-validator/actions/runs/47414546947),
  [frontend-quality #14](https://github.com/Bilalmughal-07/idea-validator/actions/runs/47414546913),
  [core-quality #33](https://github.com/Bilalmughal-07/idea-validator/actions/runs/47414546803)
  all completed successfully. Later commits need their own checks and review.
- GitHub public repository metadata and effective rules for `main` and `dev` were
  read back. Ruleset 28661638 requires PRs, one approval and strict configured status
  checks, and prevents deletion/non-fast-forward changes. Stale-review dismissal
  is disabled; workflow instructions still require review of the exact current head.

## Image security

Scanner: Trivy 0.76.2, pinned image digest
`sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb`.
Scans used read-only saved Docker image archives, vulnerability and secret scanning,
`--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1`, one worker, 1 GiB memory
and one CPU. No Docker socket was mounted. This result applies to that configured
policy; it does not assert absence of every possible vulnerability.

The old gateway had six HIGH findings across libssl3t64, openssl and
openssl-provider-legacy: CVE-2026-107494 and CVE-2026-124709, installed
3.5.9-1~deb13u1, fixed 3.5.10-1~deb13u1. Its report is
`trivy-gateway-before-2026-12-05.json`.

All ten images rebuilt at application commit b9477c7 subsequently reported zero
configured vulnerabilities and zero secret findings: gateway, profile, collection,
retrieval, guardrails, agents, orchestration, scoring, verdict and agentops. Full
reports are `trivy-<service>-after-2026-12-05.json`, including image metadata and
scanner timestamps. The verdict scan was interrupted by Docker's unexpected EOF;
its subsequent isolated rerun exited zero. The failed attempt remains recorded
in the failure log.

## Local staging boundaries

A separate Kubernetes 1.35.0 kind cluster was created with default CNI disabled.
Calico 3.33.1's manifest installed and its node DaemonSet became available. An
operator-bundle admission API incompatibility was recovered through the documented
manifest method. The pre-existing user's cluster was not reconfigured or stopped.

Docker engine interruptions stopped a deployment and its initial recovery attempt.
After reconnecting, journal recovery successfully deleted only this release's newly
created application deployments and preserved PostgreSQL/Redis and corpus PVCs.
The next deployment failed on API/TLS connectivity before mutation. Docker then
returned HTTP 500 to read-only inspection commands. The engine failure's underlying
cause is not established; no network-denial result was inferred from this outage.

The live Calico policy gate passed: collection and gateway public HTTPS timed out,
while tool-gateway received HTTP 200; DNS and internal service access passed for all
three probes. The live inventory gate passed with all 12 Deployments, PostgreSQL,
Redis, PVC, Services, HPA, NetworkPolicies and CronJobs healthy. Gateway smoke passed.

The controlled bad-rollout exercise rejected an unavailable gateway image, completed
`kubectl rollout undo`, restored the gateway and passed post-rollback smoke. A later
HPA run observed actual replica growth 2 -> 3 -> 4 under bounded internal load,
with a desired count of 5. The 25 samples and load Job cleanup are recorded in
`network-policy-calico-2026-12-05.json`, `rollout-calico-2026-12-05.json` and
`hpa-calico-2026-12-05.json`. The separate December 4 report recorded five actual replicas.
The rollback report's top-level `passed` field is false because its later rerun saw
the metrics cache temporarily empty; its rollback-specific checks are true. The
separate HPA report passed all metric and scale-out checks.

The retrieval CronJob was temporarily scheduled every minute in this isolated cluster.
Job `retrieval-evaluation-29941092` completed with `succeeded=1`, logged 20/20 and
`quality_gate=True` against the PVC corpus, and its original `47 */6 * * *` suspended
configuration was restored. Evidence is in `retrieval-scheduled-job-2026-12-05.json`.

Metrics-server required the disposable kind compatibility flag
`--kubelet-insecure-tls` because the kind node's kubelet certificate is signed by a
node-specific CA unavailable to the pod. This is local test-cluster configuration;
hosted staging must mount and use a trusted kubelet CA. Prior December 4 evidence is
retained separately and is not represented as this run.

## Jenkins and registry

An existing stopped container `iv-jenkins-local-linter` maps loopback port 18502 to
8080 and uses `idea-validator-jenkins:local-linter`. It does not prove a configured
delivery controller. The user has not identified a hosted Jenkins URL or registry
credentials. Proposed GHCR prefix: `ghcr.io/bilalmughal-07/idea-validator`.
See `docs/architecture/STAGING_RUNBOOK.md` for setup and credential-ID locations.
No credentials, registry publication, timer build or human approval are claimed.
