# Kubernetes foundation

The manifests define the application namespace, configuration/secret references, PostgreSQL
StatefulSet, Redis Deployment, six application Deployments/Services, two CronJobs, a PVC, probes,
resource requests and limits, and a default-deny egress policy. Internal DNS/service/database/cache
traffic is allowed; only collection-labeled pods receive HTTP/HTTPS internet egress for M5 source
collection.

Before applying, replace the placeholder values in `config.yaml` Secret data or use an external
secret manager. Build and load the six `idea-validator-*` images into the chosen local cluster,
then validate with:

```text
kubectl apply --dry-run=client -f k8s/
kubectl apply -f k8s/
kubectl -n idea-validator get pods,svc,networkpolicy
python scripts/verify_cluster.py --manifest-only
```

The gateway has a CPU-based HPA with a bounded scale-up/scale-down policy. Application deployments
use rolling updates with three retained revisions. Inspect and exercise them with:

```text
kubectl -n idea-validator get hpa gateway
kubectl -n idea-validator rollout status deployment/gateway
kubectl -n idea-validator rollout undo deployment/gateway
python scripts/verify_cluster.py --namespace idea-validator
```

A live cluster, metrics-server, CNI enforcement, denial/allow proof, and rollback logs remain
required before K8S requirements can be marked verified.

`collection-refresh` runs every six hours and writes the corpus snapshot to the `corpus-artifacts`
PVC. `retrieval-evaluation` runs after it and writes the 20-query baseline report to the same PVC.
Both jobs use `Forbid` concurrency and bounded failure history; inspect them with:

```text
kubectl -n idea-validator get cronjobs,jobs,pvc
kubectl -n idea-validator logs job/<job-name>
```

## Core module services

`core-services.yaml` defines internal orchestration, scoring, verdict, and AgenticOps services.
The gateway uses the module URLs in `config.yaml`. Apply the M2 run-state migration before
starting orchestration and AgenticOps in an existing database. Both services read the PostgreSQL
password from the existing Kubernetes Secret.

## Public-source egress

The `tool-gateway` deployment serves M5. The collection deployment and refresh Job reach it through
an internal Service. The existing public egress policy selects only `app: tool-gateway`. To capture
a live check in an isolated namespace on a policy-capable cluster, run:

```text
python scripts/verify_network_policy.py --context <context> --namespace <namespace> --deployment collection --deployment tool-gateway --output <report.json>
```

The check verifies that DNS works in both pods, collection cannot reach the public endpoint,
and M5 can. Pass additional `--deployment` options to extend the sample to more workloads.
