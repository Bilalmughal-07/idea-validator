# Kubernetes HPA and rollout policy

The Kubernetes manifests declare an autoscaled gateway and safe rolling updates for the six
application deployments. `scripts/verify_rollout_policy.py` checks the static contract: the gateway
HPA targets `Deployment/gateway`, stays between two and five replicas, uses a 70% CPU target, and
has bounded scale behavior. It also checks that each application deployment has matching selectors
and pod labels, `RollingUpdate` with zero unavailable and one surge, revision history of three, and
readiness/liveness probes plus resource requests and limits.

The report is structural evidence only. `live_metrics_server_verified` and
`live_rollout_rollback_verified` remain false until a real cluster demonstrates HPA observation,
successful rollout, and rollback behavior.
