# Staging acceptance follow-up, 2026-12-06

This branch builds on Bilal's [staging PR #114](https://github.com/Bilalmughal-07/idea-validator/pull/114).
Evidence below identifies the environment and the run date.

| Requirement | Latest execution evidence | Pending proof |
|---|---|---|
| M5-only public egress | December 5 Calico probe. Tool gateway received HTTP 200, and public HTTPS timed out from gateway and collection. All three deployments resolved DNS and reached internal retrieval. | Capture a fresh staging report that exercises all eleven application deployments. |
| HPA scale-out | December 5 Calico recorded actual replicas 2, 3, and 4, and the desired count reached 5. December 4's separate run recorded actual counts 2, 4, and 5. | Capture a fresh live screenshot and keep it with the matching report. |
| Staging registry | December 6 pushed ten distinct application images tagged with `3e53581fae61815e35574df781360b2b5f7fa57d` to the isolated local registry. Tool gateway shares the collection image. | A hosted registry publish and staging promotion still require hosted infrastructure. |
| Staging smoke and rollback | December 5 recorded a successful gateway smoke, controlled absent-image rollback, and post-rollback smoke on Calico. | A new staging deployment and Jenkins controlled scan, deployment, and smoke failures. |
| Nightly evaluation | December 5's Kubernetes CronJob created `retrieval-evaluation-29941092`, which succeeded with 20/20 cases. | A Jenkins timer-triggered build on the audited corpus. |

The December 5 evidence is in [NetworkPolicy](network-policy-calico-2026-12-05.json),
[HPA](hpa-calico-2026-12-05.json), [rollback](rollout-calico-2026-12-05.json), and the
[scheduled job](retrieval-scheduled-job-2026-12-05.json). The separate December 4
event is in [HPA readback](hpa-live-2026-12-04.json). The lower-load HPA observation
in the earlier audit is a different window.

## December 6 local rehearsal

The separate `kind-iv-calico-stage` Kubernetes 1.36.4 cluster started with the default
CNI disabled. Calico 3.33.1 and metrics-server 0.9.1 both completed their rollout.
Metrics-server on this disposable cluster used the documented kind compatibility flag.
The original Docker Desktop Kubernetes context was preserved.

The loopback registry published the ten commit tags. For example, gateway had registry digest
`sha256:44ea17e981e17d70a5e570937a38d1f63e694e55ced228618ec0a81113e573fd`.
The staging deploy command stopped before application mutation when the initial Secret lookup
hit an API-server TLS handshake timeout. The Docker API then returned HTTP 500 and Windows
reported zero free bytes on C:. These observations are a runtime blocker with no fresh
application policy, HPA, smoke, or rollback result inferred from the outage.

The local Jenkins build reached plugin installation and image export before the Docker stall.
The repository contains a [local Jenkins image recipe](../../deploy/jenkins/README.md).
The pipeline now retains registry push logs, checks every deployed SHA tag, records live pod
image IDs, and runs public-egress probes from each application deployment. Structural delivery
checks and 32 focused platform tests passed. Jenkins execution and screenshots remain pending.

## Resume

After restoring disk headroom and Docker health, check the isolated context's API readiness,
Calico rollout, and metrics API. Redeploy the SHA release, capture the all-application policy
and HPA reports, then run the Jenkins success and controlled failure paths using the
[staging runbook](../architecture/STAGING_RUNBOOK.md). Collect registry digests, smoke and
recovery output, one timer-triggered evaluation, and screenshots alongside the raw checks.
