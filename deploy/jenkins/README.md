# Local Jenkins staging rehearsal

Build the local controller image with the repository's Python, Node, Docker,
kubectl, Trivy, and Pipeline dependencies.

```text
docker build -f deploy/jenkins/Dockerfile.local -t iv-acceptance-jenkins:local .
```

Use this image for a dedicated controller with an authenticated, loopback-only
dashboard. Give its single executor access to a trusted checkout, a separate
staging kubeconfig, the audited corpus, and the Docker daemon for this rehearsal.
Docker daemon access gives the executor control over the Docker host. Keep this
executor limited to the reviewed project job and avoid running untrusted jobs on it.

Configure the job and its credential as described in the
[staging runbook](../../docs/architecture/STAGING_RUNBOOK.md). Choose the
isolated registry and staging context when running the local rehearsal. Use a
separate hosted controller, registry, and staging credential for hosted evidence.
