# Merged dev staging delivery, 6 December 2026

Local Jenkins was retargeted from the feature branch to `dev`. Build 16 checked out
`d3fa07adf378939131e234890aa8908d17d63c5a`, passed its quality and Trivy gates, pushed
the ten images to the loopback registry, and completed staging deployment and smoke.
The archived deployment report matched the full commit tag on all eleven application
deployments. A separate kubectl readback confirmed the running gateway image tag.
The Jenkins job also archived its live Calico verification, rollback and retrieval
evaluation receipts. This run used baseline scoring.

The new Traefik routes were exercised separately on the same local kind cluster.
A request through the Ingress returned HTTP 200 for the web UI, and
`/api/ready` returned service `gateway` with status `ready`.
The exact commands are in the staging runbook and `scripts/smoke_ingress.py`.

Build 16 proves post-merge delivery of the above commit. Later release commits need
their own Jenkins checkout, rollout, smoke, and model readiness results.
