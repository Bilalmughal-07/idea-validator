# Blockers and Human Actions

On 2026-12-06, the isolated staging rerun stopped before application mutation when Docker
Desktop returned HTTP 500 and Windows reported zero free bytes on C:. The current evidence,
including earlier Calico and HPA observations, is in
[`STAGING_ACCEPTANCE_2026-12-06.md`](../docs/evidence/STAGING_ACCEPTANCE_2026-12-06.md).
A hosted Jenkins controller, registry, and staging credential are still needed for hosted proof.

## Current architecture readback, 2026-12-05

- Resolved: repository is public; effective main/dev rules require PRs, one approval
  and strict configured checks. All three hosted workflows passed at b9477c7.
  Earlier private-plan and quota blockers below are historical.
- Resolved locally: all ten application images passed configured Trivy scanning.
- Resolved locally: Calico M5-only denial, complete live inventory, smoke, rollback,
  automatic PVC-backed retrieval and HPA scale-out all have current evidence. The
  disposable kind HPA run uses `--kubelet-insecure-tls`; hosted staging still needs
  a trusted kubelet CA.
- Pending: hosted Jenkins controller/agent and registry credential setup. A stopped
  local linter on localhost:18502 does not establish hosted delivery. See
  `docs/architecture/STAGING_RUNBOOK.md` for where to find or create those settings.
- Pending: stable Docker/isolated-cluster API for Calico workload, current scheduled
  execution and staging verification. Interrupted application mutation was recovered
  using its journal; PVCs were retained. No API outage was treated as proof of deny.
- Pending: latest-head review/CI on PR #114, dependency PR #112, M10 evidence,
  screenshots and genuine final human confirmation.
- The user has provided an NVIDIA GTX 1650 for local M10/M10t execution. The agent must
  verify the actual GPU, CUDA visibility, VRAM and framework support before training; no
  training result may be claimed until the command output and evaluation artifacts exist.
- Human-checked labels, member signatures, contribution confirmation and genuine peer reviews
  remain human-evidence requirements. The agent may prepare all datasets, worksheets, training,
  evaluation and documentation around them, but must not fabricate those human actions.

| ID | Blocker/action | Impact | Workaround/status |
|---|---|---|---|
| B-001 | Authenticate Hanan's GitHub session and confirm username/roll numbers | Hanan-owned commits cannot receive a Hanan-authored PR until authenticated | Use verified stored account `ranahananshafique` provisionally; Bilal PR #14 follows the Bilal rule |
| B-002 | Configure protected `main`, required checks and genuine review | Cannot verify collaboration requirements | Local docs and code can proceed |
| B-005 | GitHub currently defaults to the first pushed branch instead of `main` | PR base/default workflow is not yet correct | Set default branch in repository settings before merging feature work |
| B-003 | Choose a NetworkPolicy-capable local cluster | Required K8s evidence | Record decision before deployment phase |
| B-004 | Obtain approved public API/model credentials if needed | Some connectors/model comparisons | Keep interfaces configurable and use permitted public sources |
| B-005 | GitHub private-plan limitation prevents branch protection | Required peer-review/check enforcement cannot be verified | `main` is now default; enable Pro or make the repository public before merging feature work |

## Runtime readback, 2026-12-04

| ID | Blocker/action | Impact | Workaround/status |
|---|---|---|---|
| B-006 | Active Kubernetes CNI is `kindnet` and does not enforce the non-collection public-egress deny | Live NetworkPolicy requirement is not verified | Static policy checks and collection/internal positive probes pass; use a policy-enforcing CNI for final evidence |
| B-007 | No local Jenkins or Trivy executable and no configured hosted Jenkins/registry endpoint | Live scan, registry publication, staging, nightly, and hosted rollback evidence cannot be claimed | Structural contracts and local Docker Compose build pass; provide authorized hosted infrastructure for final run |
| B-008 | Retrieval CronJob remains suspended, so an automatic nightly trigger is not verified | Jenkins-triggered and scheduled nightly evidence is incomplete | Current image/input contract was patched and a one-off PVC-backed Job passed 20/20; enable a controlled schedule for final evidence |
| B-009 | Final runtime screenshots and human contribution/signature confirmation are external evidence | Submission package remains incomplete | Capture after final runtime deployment and obtain genuine member confirmation |
