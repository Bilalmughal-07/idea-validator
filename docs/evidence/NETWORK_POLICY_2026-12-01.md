# NetworkPolicy Evidence — 2026-12-01

## Scope

This evidence records the static Kubernetes manifest verification for the egress policy contract. The verifier checks that the cluster declares default-deny egress, permits bounded DNS and internal service traffic, and grants wide internet egress only to the collection workload on TCP ports 80 and 443.

## Result

- Command: `.venv\\Scripts\\python.exe scripts/verify_network_policy.py`
- Mode: `manifest-only`
- Policy count: `3`
- Result: passed
- Live CNI enforcement: **not verified**

The JSON report is stored at `docs/evidence/NETWORK_POLICY_2026-12-01.json`. A live cluster test is still required to demonstrate denied internet traffic for non-collection workloads and allowed traffic for collection, DNS, and internal services.
