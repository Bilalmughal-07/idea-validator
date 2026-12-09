# Staging architecture and acceptance

## Resume the local fine-tuned deployment after a Windows restart

From the repository root in PowerShell, run:

```powershell
.\scripts\start_local_kubernetes.ps1
```

The launcher uses the existing `iv-calico-stage` cluster, its saved kubeconfig next to the
checkout, and the loopback registry. It waits for the fine-tuned scorer, gateway and ingress,
then opens [Idea Validator](http://127.0.0.1:18080/ui/). Use `-NoBrowser` for a terminal-only
check or `-Port 18081` to choose another port.

## Browser entry and model delivery

After creating the application namespace, install the pinned staging Ingress controller
with `kubectl --context <staging-context> apply -f deploy/staging-ingress-controller.yaml`.
Jenkins applies the two application Ingress routes during staging and checks the web UI at
`/` and API readiness at `/api/ready`. For a local browser, forward port 8000 from
`service/traefik` in the `idea-validator-ingress` namespace. HTTP is local to staging.

To include M10, merge the LoRA adapter using `python -m scripts.merge_m10_adapter` and set
the Jenkins parameter `M10_MODEL_DIR` to the resulting directory on the Jenkins agent.
The image build consumes it as a separate Docker context. Use the selected local registry
for the model image. Jenkins checks that the scoring pod reports a configured primary.
With no model directory, the release uses the deterministic baseline.
On Docker Desktop, copy the merged directory into the agent's Linux storage and check
the shard checksums before selecting it. The image build opens each safetensors shard
before the image is scanned or published.

The CPU scoring image applies per-channel INT8 to the model's feed-forward layers and keeps
attention and the output layer in FP32. It uses the merged LoRA checkpoint's next-token
probabilities to choose a score from 0 to 5 for each cited excerpt. Confidence is the model's
relative probability over those six allowed choices. This bounds inference to one batched
forward pass per idea. The saved model files stay unchanged. The model deployment replaces
the scoring pod without a surge so it fits on a single kind node.
Use the deployer's `--require-m10` flag to check that Discover and Validate both return
six cited scores from the fine-tuned model, including the scoring steps recorded in their traces.

A local job can verify `dev` through **Build with Parameters** and enable staging and
registry publication. For the job tracking `main`, configure `IV_AUTO_DELIVER_MAIN=1`,
`IV_STAGING_REGISTRY` and `IV_STAGING_CORPUS` in its trusted environment, and optionally
`IV_STAGING_MODEL_DIR`. A polled change on `origin/main` enters automatic staging delivery.
Timer builds run the corpus and retrieval gates, verdict evaluation, and agent behavior checks.
The retrieval deployment keeps its sparse vectors in a SQLite store on the corpus PVC.

Issue #113 covers the staging corrections after acceptance PR #112. M5 is the
`tool-gateway` deployment. Collection, gateway and every other application use
internal services and cannot access public hosts directly.

## Separate policy-enforcing cluster

Install kind from its official release and verify the published executable checksum.
Run from the repository root:

```powershell
python -m scripts.bootstrap_policy_cluster --name idea-validator-staging --kubeconfig .staging-state/staging-kubeconfig
$env:KUBECONFIG = (Resolve-Path .staging-state/staging-kubeconfig).Path
```

The bootstrap uses `deploy/kind-calico.yaml`: Kubernetes 1.35.0 is pinned by digest,
kindnet is disabled, and Calico 3.33.1 is installed using its manifest installation.
It refuses an existing cluster or kubeconfig. It never deletes or reconfigures the
Docker Desktop cluster. On a partial failure, inspect the new cluster and complete
the failed installation step explicitly; do not remove healthy user workloads.

Sources: [kind release image digest](https://github.com/kubernetes-sigs/kind/releases/tag/v0.31.0),
[Calico installation](https://docs.tigera.io/calico/latest/getting-started/kubernetes/kind).

Provision the `idea-validator` namespace and the `idea-validator-secrets` Secret
through the administrator's credential workflow before deployment. The renderer
excludes the placeholder Secret in `k8s/config.yaml`. Supply registry pull credentials
through a namespace ServiceAccount/imagePullSecrets when the registry is private.
Provision metrics-server with a certificate configuration appropriate for the cluster
before the HPA gate. These credentials must never enter Git or public evidence.

## Jenkins controller and Linux agent

### Where to find the connection settings

The Jenkins URL is the address used to open the Jenkins dashboard. If Jenkins has
not been installed, there is no existing URL or credential ID to retrieve. A local
installation commonly uses `http://localhost:8080`; confirm the configured port
instead of assuming that address exists.

Open **Manage Jenkins > Credentials > System > Global credentials** to find
credential IDs. This pipeline expects a username/password entry with ID
`idea-validator-registry`; create that entry in Jenkins if it is absent. For GHCR,
the username is the authorized GitHub account and the password field holds its
registry credential. Enter secrets directly in Jenkins, never in chat or Git.

For this repository, the proposed GHCR image prefix is
`ghcr.io/bilalmughal-07/idea-validator`; individual images append `/gateway`,
`/profile`, and the other service names. This is a proposed destination, not proof
that images have been published. GitHub profile **Packages** shows existing
packages. Configure the registry credential and agent before a publication run.

References: [Jenkins credentials](https://www.jenkins.io/doc/book/using/using-credentials/),
[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry).

Configure a Pipeline from SCM using this repository, the reviewed integration/release
branch, and the root `Jenkinsfile`. Use a Linux agent with Python dependencies from
`requirements-dev.txt`, Node/npm, Docker, kubectl and Trivy installed. An SCM polling
trigger handles a controller that GitHub cannot reach; the daily timer runs evaluation.

Configure `idea-validator-registry` as a Jenkins username/password credential. Bind
the staging kubeconfig as a Jenkins Secret File and expose its path as `KUBECONFIG`.
Set `IV_STAGING_CONTEXT` explicitly and `IV_STAGING_SMOKE_NICHE` to a niche represented
by the real corpus. The kubeconfig must support noninteractive access from the agent;
a Windows-only credential helper cannot run inside a Linux agent.

Pipeline parameters:

| Parameter | Purpose |
|---|---|
| `REGISTRY` | Actual registry host/repository prefix; never the example.invalid default |
| `PUSH_IMAGES=true` | Publish scanned images tagged with the full commit SHA |
| `DEPLOY_ENV=staging` | Deploy exclusively to `IV_STAGING_CONTEXT` |
| `CORPUS_SNAPSHOT` | Agent-local audited public JSONL with its adjacent `.manifest.json` |
| `RUN_EVALUATION=true` | Exercise nightly checks manually; timer builds also run them |
| `EXERCISE_ROLLBACK=true` | Reject a bad gateway image and restore the captured revision |
| `OBSERVE_HPA=true` | Generate bounded internal load, observe real replica growth, clean up |
| `FAILURE_MODE` | `none`, or separate controlled `scan`, `deploy`, `smoke` failure runs |

The corpus is not committed. Mount or securely transfer the retained public snapshot
to the agent. Evaluation fails if it is absent or below the baseline. A clean staging
PVC is seeded from the audited snapshot; an existing corpus is preserved and audited.
The seeded data must also support the configured smoke niche.

## Promotion and recovery

Validation and nightly evaluation precede image publication and cluster mutation.
Scan reports and per-image push logs are retained in `ci-artifacts`.
A failed scan stops publication.
The renderer generates all application deployments and both schedules using full-SHA
registry tags. M5 uses the collection implementation image with its separate tool API.

Before application mutation, the deployer captures deployment revisions and original
CronJob specs in `.staging-state/<build>.json`, then suspends existing schedules.
Active scheduled jobs must finish before promotion. The journal can include private
configuration and is mode 0600 on Linux; it is ignored by Git and excluded from Jenkins
artifact uploads. Do not publish it.

Application rollout, functional smoke, M5 network policy and subsequent runtime gates
must pass before the final schedule activation stage. Recovery restores prior revisions,
removes only newly introduced application deployments and restores prior CronJob specs.
Repeated successful recovery is a no-op; another cluster's journal is rejected.
Every recovery target is attempted and any failure leaves the build failed.
PVCs, database data, forward-only migrations and platform resources are preserved;
database schema changes must stay backward compatible with the previous application.

## Acceptance commands

```powershell
python scripts/verify_network_policy.py --context kind-idea-validator-staging --output ci-artifacts/network-policy-live.json
python scripts/verify_cluster.py --context kind-idea-validator-staging
python scripts/verify_rollout_policy.py --live --context kind-idea-validator-staging --exercise-rollback --output ci-artifacts/rollback-live.json
python scripts/verify_rollout_policy.py --live --context kind-idea-validator-staging --observe-hpa --load-hpa --require-hpa-scale-out --hpa-observation-seconds 180 --output ci-artifacts/hpa-live.json
```

M5 must reach public HTTPS. The Jenkins stage probes every application deployment.
Each non-M5 deployment must time out or reject the public connection while DNS and
internal retrieval stay available. Jenkins also verifies the SHA tag of every deployment
and archives the pod image digests before activating the schedules. A command error, DNS failure,
missing deployment, unavailable metric or a desired replica count alone cannot prove
acceptance. Record output and screenshot evidence from the actual run.

Both CronJobs have UTC schedules, bounded missed-start deadlines, retry limits,
execution deadlines, a shared PVC and retained failure history. Retrieval evaluates
the PVC-backed corpus with `--input`. One-off Jobs prove command execution; capture
an automatically scheduled Job and a Jenkins timer build separately for final evidence.

Record one passing Jenkins run and controlled failing scan/deploy/smoke runs, registry
digests, rollout revisions, rollback recovery, network probes and scheduled reports.
The [Project Guide](../../Project_Guide.pdf) (§8) permits a local Jenkins controller with SCM
polling. Configure its delivery job for the integration branch and record the merged commit SHA.
