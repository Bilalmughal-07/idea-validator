# NetworkPolicy evidence

The manifest set applies default-deny egress, allows DNS and internal service ports, and grants
wide TCP 80/443 egress to only the `app: collection` workload. The collection policy is the M5
internet exit; retrieval, agents, guardrails, gateway, profile, databases, and other workloads do
not receive a wide `ipBlock` egress rule.

`scripts/verify_network_policy.py` checks this manifest scope and writes a structural report. Its
`live_cni_enforcement_verified` field remains `false` until a NetworkPolicy-capable cluster proves
both denied non-collection internet access and allowed collection access.

Use `python scripts/verify_network_policy.py --live` for the bounded cluster probe. It fails closed
when the cluster is unavailable and records the internal-service, collection-HTTPS, and
non-collection-denial results. The 2026-12-03 kindnet readback showed that the manifests were
present but non-collection public access was still allowed, so the live requirement remains open.
