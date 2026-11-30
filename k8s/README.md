# Kubernetes foundation

The manifests define the application namespace, configuration/secret references, PostgreSQL
StatefulSet, Redis Deployment, six application Deployments/Services, probes, resource requests and
limits, and a default-deny egress policy. Internal DNS/service/database/cache traffic is allowed;
only the collection pod receives HTTP/HTTPS internet egress for M5 source collection.

Before applying, replace the placeholder values in `config.yaml` Secret data or use an external
secret manager. Build and load the six `idea-validator-*` images into the chosen local cluster,
then validate with:

```text
kubectl apply --dry-run=client -f k8s/
kubectl apply -f k8s/
kubectl -n idea-validator get pods,svc,networkpolicy
```

A live cluster, CNI enforcement, denial/allow proof, rollout, autoscaling, and rollback evidence
remain required before K8S requirements can be marked verified.
