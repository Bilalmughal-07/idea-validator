# HPA and rollout-policy evidence — 2026-12-01

## Scope

This evidence records static Kubernetes manifest verification for K8S-003. The verifier checks the
gateway HPA target, replica bounds, CPU target, bounded scale behavior, application deployment
selectors, rolling-update limits, revision history, probes, and resources.

## Result

- Command: `.venv\\Scripts\\python.exe scripts/verify_rollout_policy.py`
- Mode: `manifest-only`
- Result: passed
- Live metrics-server evidence: **not verified**
- Live rollout/rollback evidence: **not verified**

The JSON report is stored at `docs/evidence/ROLLOUT_POLICY_2026-12-01.json`. A real cluster run is
still required to demonstrate HPA observation, a successful rollout, and rollback behavior.
