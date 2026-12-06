# Deadline execution plan — 2026-12-06

This is the implementation backlog for the mandatory gaps identified from `Project.pdf`,
`Project_Guide.pdf`, `AGENTS.md`, the traceability matrix, and the final audit. A task is only
marked complete after its implementation, execution, evidence artifact, and documentation are
present. Claims are never upgraded from source existence alone.

## P0 — unblock the integration branch

| Task | Acceptance evidence | Status |
|---|---|---|
| Fix M10 branch mypy failures | `ruff`, `mypy schemas services scripts`, and full tests pass | In progress |
| Reconcile stale M10 evidence | Training report references only tracked artifacts and actual command output | In progress |
| Reconcile state/audit/backlog | No contradictory corpus, training, or release claims | Pending |

## P1 — complete M10 locally on the RTX 4060

| Task | Acceptance evidence | Status |
|---|---|---|
| Obtain a real labeled JSONL set | 300 examples, six dimensions, all score levels, evidence IDs, idea-level split | Blocked on genuine labels |
| Perform 60 human checks | Signed reviewer/timestamp/decision/notes manifest; 10 checks per dimension | Blocked on human annotation |
| Run QLoRA training | CUDA device record, model parameter count 1B–3B, training manifest, saved adapter | Pending |
| Serve the adapter | `/score`, `/health`, `/ready`, schema validation, one retry then fallback | Implemented; runtime proof pending |
| Compare base/fine-tuned/hosted | JSON validity, MAE, within-one, evidence citation, latency, cost, non-help case | Pending |

## P2 — prove end-to-end product behavior

| Task | Acceptance evidence | Status |
|---|---|---|
| Start Docker Compose stack | All services healthy and non-root | Pending |
| Run auth/profile flow | Register, login, persisted profile read/update | Pending |
| Run Discover | Ranked ideas, verdict/reason, citations, live progress, cost | Pending |
| Run Validate | Clarification, scoring, deterministic verdict card, insufficient evidence | Pending |
| Run approval/challenge/what-if/history/compare | Positive and negative paths plus versioned records | Pending |
| Capture UI screenshots | Required Project/Guide screenshot matrix with timestamps | Pending |

## P3 — make data and retrieval acceptance reproducible

| Task | Acceptance evidence | Status |
|---|---|---|
| Refresh permitted corpus | At least 1,500 unique cards from at least three approved sources | Pending |
| Audit provenance and sanitization | Stable IDs, dates, source URLs, no secrets, poisoned-text handling | Pending |
| Rebuild retrieval index | Card IDs preserved, filters/reranking/citations present | Pending |
| Run 20-query evaluation | 20/20 acceptance gate and retained failing regression case | Pending |
| Rebuild trend report | Monthly series, rising/flat/saturated/gap outputs | Pending |

## P4 — prove delivery and Kubernetes requirements

| Task | Acceptance evidence | Status |
|---|---|---|
| Run image builds and Trivy | All deployable images built and HIGH/CRITICAL scan result retained | Pending |
| Deploy to policy-enforcing CNI | All workloads, PVCs, probes, CronJobs, HPA and services healthy | Pending |
| Prove egress boundary | Non-M5 public access denied; M5 public access allowed | Pending |
| Prove HPA and rollback | Scale-out observation, bad rollout, undo, recovery smoke | Pending |
| Run Jenkins happy path | Full-SHA build, registry push, staging deploy, smoke and artifacts | Pending |
| Run Jenkins failure path | Scan/deploy/smoke failure stops promotion and rolls back | Pending |

## P5 — finalize collaboration and submission evidence

| Task | Acceptance evidence | Status |
|---|---|---|
| Complete cross-member reviews | Genuine Bilal/Hanan reviews on each release PR | Pending |
| Resolve branch protection/publication state | Main protected or documented platform limitation | Pending |
| Complete report and ADRs | ≤10-page report, at least three decision records, limitations | Pending |
| Complete AI log and contribution table | Matches actual history and signed by both members | Pending |
| Merge `dev` to `main` | All mandatory checks green and release PR reviewed | Pending |

## Evidence integrity rule

The repository must distinguish `implemented`, `executed locally`, `hosted-verified`, and
`human-signed`. Synthetic labels, source-level manifests, generated screenshots, or unexecuted
reports cannot satisfy a human, hosted, or runtime gate.
