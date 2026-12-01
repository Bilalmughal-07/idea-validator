# NetworkPolicy evidence

The manifest set applies default-deny egress, allows DNS and internal service ports, and grants
wide TCP 80/443 egress to only the `app: collection` workload. The collection policy is the M5
internet exit; retrieval, agents, guardrails, gateway, profile, databases, and other workloads do
not receive a wide `ipBlock` egress rule.

`scripts/verify_network_policy.py` checks this manifest scope and writes a structural report. Its
`live_cni_enforcement_verified` field remains `false` until a NetworkPolicy-capable cluster proves
both denied non-collection internet access and allowed collection access.
