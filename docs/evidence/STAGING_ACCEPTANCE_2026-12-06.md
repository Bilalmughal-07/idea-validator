# Staging acceptance follow-up, 2026-12-06

This branch builds on Bilal's [staging PR #114](https://github.com/Bilalmughal-07/idea-validator/pull/114).
Evidence below identifies the environment and the run date.

The [Project Guide](../../Project_Guide.pdf) (§8, pages 5–6) assigns pull-request checks to GitHub
Actions and delivery and nightly evaluation to Jenkins. It permits running Jenkins locally with
SCM polling. The runs below exercised Bilal's feature branch. After the staging PRs merge, point
the delivery job at `dev` and verify that polling builds the merged SHA.

| Requirement | Latest execution evidence | Follow-up |
|---|---|---|
| M5-only public egress | December 6 Calico probe. All eleven deployments resolved DNS and reached internal retrieval. Tool gateway received HTTP 200 from the public endpoint, and HTTPS timed out from the other ten deployments. | |
| HPA scale-out | December 6 gateway load test. Actual replicas grew from 2 to 4 to 5. The verifier removed the load job. | |
| Staging registry | Local Jenkins build #4 pushed ten application images and verified eleven deployment tags against `49bd7d59a9fceb827261f39e8a300b9b62734e4a`. Tool gateway shares the collection image. | Verify promotion of the merged `dev` SHA. |
| Staging smoke and rollback | Local Jenkins build #4 passed smoke and controlled rollback. Builds #8, #9, and #10 exercised controlled scan, deployment, and smoke failures. | Verify the post-merge delivery run. |
| Nightly evaluation | Local Jenkins build #4 passed 20/20 on demand, and timer-triggered build #13 passed 20/20 on the audited corpus. December 5's automatic Kubernetes CronJob also passed 20/20. | |

The December 5 evidence is in [NetworkPolicy](network-policy-calico-2026-12-05.json),
[HPA](hpa-calico-2026-12-05.json), [rollback](rollout-calico-2026-12-05.json), and the
[scheduled job](retrieval-scheduled-job-2026-12-05.json). The separate December 4
event is in [HPA readback](hpa-live-2026-12-04.json). The lower-load HPA observation
in the earlier audit is a different window.

## December 6 setup and first attempt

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
checks and 32 focused platform tests passed.

## December 6 deployment and live verification

After Docker recovered, the user ran the staging deploy command for
`3e53581fae61815e35574df781360b2b5f7fa57d`. Their deployment transcript reports eleven successful
rollouts, a passing audit of 1,500 cards across three sources, and both CronJobs created.
The smoke request returned six scores, five evidence items, seven trace records, and
`INSUFFICIENT_EVIDENCE`. The corpus snapshot SHA-256 was
`8dec805e8c65408618e999405174ed3b831fa249aee5e49c5bf9fbe7fd44cb9e`.

- The independent [cluster inventory](cluster-calico-2026-12-06.json) passed with every required
  application deployment ready.
- The [NetworkPolicy report](network-policy-calico-2026-12-06.json) records DNS, internal retrieval,
  and direct public HTTPS probes from all eleven deployments in the isolated Calico context.
- The [HPA report](hpa-live-2026-12-06.json) records 37 samples over 180 seconds, five actual
  gateway replicas at peak, CPU utilization peaking at 353% of the CPU request against a 70%
  target, and successful load-job cleanup.
- The local screenshot archive includes a browser capture of the verification report rendered
  from the two live JSON reports.

## Jenkins rehearsal

The dedicated loopback Jenkins controller started and reached Docker and the Kubernetes
readiness endpoint. Its declarative validator identified the missing Timestamper plugin required
by `timestamps()`. The local controller recipe now includes the plugin.

Build 1 stopped at the Git plugin's local-checkout restriction. The controller now checks out
Bilal's GitHub branch using HTTPS. Build 2 checked out the expected commit and stopped at the
Prepare stage. A pipeline-level `environment` declaration kept `IMAGE_TAG` empty after Groovy
assigned the validated SHA. The same declaration pattern affected the deployment-started flag.
The pipeline now validates and records the SHA before exporting it, and sets the rollback flag
in the stage that owns it. Both contract verifiers were updated to check the revised behavior.

Build #4 passed validation, ten image scans and pushes, exact tag checks for eleven deployments,
smoke, a controlled gateway rollback, and the on-demand evaluation with 20 of 20 cases passing.
The staging promotion used `49bd7d59a9fceb827261f39e8a300b9b62734e4a`. The pipeline enabled
both Kubernetes schedules after the gates passed.

Builds #8, #9, and #10 started with fresh evidence directories at
`1d8ffb76504ce8aa9af3a03b2201de60d98e5b1b`. Build #8 stopped before push. Builds #9 and #10
reached the intended deployment and smoke failures and each rolled back all eleven deployments.
An independent readback after build #10 found all eleven ready at the build #4 SHA. Both
Kubernetes CronJobs were active and the gateway readiness endpoint returned HTTP 200.
The [Jenkins run record](jenkins-local-2026-12-06.json) includes the observed results and
artifact listings. Jenkins build #13 started from a one-time local calendar trigger, audited all
1,500 cards, and passed 20 of 20 retrieval cases with full citation coverage. The regular Jenkins
schedule was restored after the exercise. The [caption index](SCREENSHOTS_2026-12-06.md) describes
the Jenkins images in the local screenshot archive.
