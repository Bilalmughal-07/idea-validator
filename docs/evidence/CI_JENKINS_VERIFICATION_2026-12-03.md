# CI and Jenkins verification — 2026-12-03

## Implemented controls

- GitHub Actions runs on pull requests and pushes to `dev`/`main`.
- Python quality explicitly runs lint, type checking, backend tests, Verdict Engine tests,
  schema/documentation checks, Docker and Kubernetes manifest checks, and retrieval evaluation.
- Frontend quality runs lint, TypeScript checking, component tests, production build, and the
  dependency audit without `continue-on-error`.
- JUnit and retrieval reports are uploaded with `if: always()` so failed runs retain evidence.
- The six-service Docker matrix builds commit-SHA tags and fails on HIGH/CRITICAL Trivy findings.
- Jenkins validates the full checkout SHA, builds and scans SHA-tagged images, gates registry push
  behind Jenkins credentials, deploys the exact pushed tags to staging, runs smoke checks, archives
  evidence, and rolls back the gateway after a failed staging promotion.

## Executed verification

| Check | Result |
|---|---|
| Platform regression tests | 12 passed |
| Frontend lint and TypeScript checks | Passed |
| Frontend component tests | 2 passed |
| Frontend production build | Passed |
| Ruff on delivery verifier/tests | Passed |
| Mypy on delivery verifiers | Passed |
| `python scripts/verify_delivery.py` | Structural checks passed; `live_runs_verified: false` |
| `python scripts/verify_docker.py` | Structural checks passed for all six services |
| GitHub workflow YAML parse | Passed |

## Evidence boundary

No hosted GitHub Actions green/failing pair is claimed because the included Actions quota is
exhausted. No Jenkins happy-path run is claimed because no Jenkins controller, registry
credentials, or staging cluster was available in this local session. Those are external execution
requirements, not replaced by the structural verifier.
