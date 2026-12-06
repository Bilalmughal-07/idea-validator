# Acceptance evidence — 2026-12-04

This record contains only commands executed against the current local branch and
the running Docker Desktop Kubernetes cluster. It does not claim hosted Jenkins,
registry, GitHub Actions, screenshots, or human review that was not observed.

## Corpus and retrieval

- Refresh command: `python -m scripts.collect_corpus --target 1500 --max-runtime-seconds 900`
- Snapshot: `data/local/corpus/acceptance-refresh-v2.jsonl`
- Snapshot SHA-256: `34ecd9816bb443d712e5110d821635f0a7365274027e5926c4d0bdcf3dcb10e4`
- Result: 1,500 cards from `dev_to` (658), `github` (743), and `hacker_news` (99).
- Collection metrics: 1,596 cards seen, 96 duplicates removed, 46 GitHub HTTP failures
  recorded and handled by the bounded retry path.
- Corpus audit: passed count, three-source coverage, dates, provenance, sanitization,
  stable IDs, unique URLs, secret-free fields, and manifest hash checks.
- Retrieval command: `python -m scripts.evaluate_retrieval --input ...`
- Result: 20/20 cases passed, citation coverage 1.0, quality gate `true`.
- Index result: 1,500 cards, 1,506 chunks, 5,884 keyword terms, and 1,506 deterministic
  vectors; stable IDs, URL uniqueness, citation metadata, and snapshot hash passed.

The retrieval implementation now indexes title and summary content, returns the
normalized searchable evidence text, covers distinct query terms in top-k results,
and matches bounded common inflections. The regression suite covers these behaviors.

## Runtime evidence

- Docker Engine `29.9.3` was available.
- `docker compose build` built all 11 application images successfully.
- Live Kubernetes cluster verification passed for the namespace, deployments,
  StatefulSet, services, endpoints, PVC, HPA, CronJobs, Jobs, policies, config
  metadata, logs, and rollout status.
- Controlled rollout evidence passed: absent-image rollout rejected, rollback
  succeeded, recovery succeeded, and post-rollback gateway smoke passed.
- HPA evidence passed under temporary in-namespace load: CPU reached 129–195%,
  desired replicas moved from 2 to 4 and then 5, and the load pods were deleted.
- A one-off Job created from the suspended retrieval CronJob ran against the current
  PVC-backed snapshot and reported `retrieval cases=20 passed=20 quality_gate=True`.
  This is recorded in `nightly-evaluation-live-2026-12-04.json`; it is not claimed as
  an automatic nightly trigger because the CronJob remains suspended.

Evidence files:

- `cluster-live-2026-12-04.json`
- `rollout-live-2026-12-04.json`
- `hpa-live-2026-12-04.json`
- `network-policy-live-2026-12-04.json`

## Remaining blockers

- The live cluster runs `kindnet`. Internal service access and collection public
  HTTPS passed, but a non-collection probe also reached `https://example.com`.
  Therefore live NetworkPolicy denial is **not verified**; a policy-enforcing CNI
  is still required.
- Structural Jenkins and scheduled-evaluation contracts pass. The live retrieval
  CronJob remains suspended, but its current one-off PVC-backed evaluation passed
  20/20. Automatic nightly scheduling and Jenkins-triggered evaluation remain
  unverified.
- No `jenkins` or `trivy` executable is available locally. Hosted Jenkins execution,
  registry publication, hosted scan evidence, staging deployment, and rollback
  evidence remain unverified.
- Protected GitHub branches, hosted Actions after quota reset, human signatures,
  contribution confirmation, and final runtime screenshots remain external actions.

The project is not marked submission-ready while these blockers remain.
