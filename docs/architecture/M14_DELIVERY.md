# M14 delivery verification

The repository contains two delivery paths: GitHub Actions runs on every pull request and on pushes
to `main`; Jenkins validates, builds, scans, optionally pushes, optionally deploys to staging, runs
a smoke check, and performs nightly evaluation. Trivy and Jenkins shell commands fail closed before
promotion.

`scripts/verify_delivery.py` parses the workflow and Jenkinsfile and checks the required structural
contracts without pretending that a live runner, registry, cluster, or Jenkins controller ran. It
reports `mode: structural` and `live_runs_verified: false` when run locally. The same verifier is
invoked by the Actions Python-quality job, Jenkins validation, and `make verify-delivery`.
