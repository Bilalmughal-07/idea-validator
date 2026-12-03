# Jenkins failure gates and nightly evaluation — 2026-12-03

## Implemented controls

- `FAILURE_MODE=scan` fails after scanning and before the registry push stage.
- `FAILURE_MODE=deploy` fails after staging image updates and invokes rollback in the failure path.
- `FAILURE_MODE=smoke` fails after the smoke command and invokes rollback in the failure path.
- Staging rollback covers every application deployment and waits for each deployment to recover.
- Jenkins nightly evaluation writes a retrieval report and a scheduled-contract report to archived
  evidence.
- The collection-refresh and retrieval-evaluation CronJobs use bounded schedules, `Forbid`
  concurrency, `OnFailure` restart, retry/history limits, and the corpus PVC.
- Retrieval evaluation uses the committed baseline fields and persists its report under the PVC mount.

## Executed verification

| Check | Result |
|---|---|
| Platform regression suite | 14 passed |
| Delivery contract verifier | Passed; all checks present |
| Scheduled-evaluation verifier | Passed; no missing checks |
| Ruff and mypy on new verifiers | Passed |

## Evidence boundary

The controlled modes and negative contract tests are implemented, but no live Jenkins failure run or
Kubernetes CronJob success/failure run is claimed. Those require a configured Jenkins controller,
registry credentials, a staging cluster, and PVC-backed runtime access.
