# Master Implementation Plan

## Execution principles

1. Requirements and contracts first; no feature is accepted without a verification method.
2. Thin end-to-end Kubernetes path early, then deepen each module.
3. Deterministic verdict engine before model or agent sophistication.
4. Real public evidence only; every claim remains traceable.
5. Separate planned, implemented and verified states.

## Phases

| Phase | Objective | Main outputs | Exit gate |
|---|---|---|---|
| 0 | Requirements and harness | traceability, checklists, state, decision records | All known requirements mapped; commands and state files exist |
| 1 | Repo, contracts and platform skeleton | schemas, repo workflow, Compose, CI, minimal K8s | Clean PR checks and health endpoints for skeleton |
| 2 | Gateway, auth, profile, persistence, cache | M1/M2 and migrations | Auth/profile/history integration passes |
| 3 | Deterministic verdict engine | M11 code/config/rubrics/tests | Worked example and boundary suite pass reproducibly |
| 4 | Tool layer and scouts | M4/M5 connectors, policy, snapshots, CronJobs | Public-source connector and network controls verified |
| 5 | Ingestion and hybrid RAG | M6/M6i, >=1,500 cards, 20-query set | Evidence IDs and retrieval gate pass |
| 6 | Niche and trend analysis | M7 clusters/time series/gaps | Trend outputs feed generation/validation |
| 7 | Agents and scoring model | M8/M9/M10/M10t | Four scorers, fine-tuning data and comparison verified |
| 8 | End-to-end UX and orchestration | M3, Discover/Validate, live activity, approvals | U1-U10 automated/manual flow evidence |
| 9 | Operations and deployment | M12-M14, Jenkins, K8s, NetworkPolicy | Green/failing pipelines, rollout/rollback and denial/allow proof |
| 10 | Evaluation and tuning | labelled set, confusion matrices, drift/behaviour reports | Tuned thresholds and model/RAG evaluation published |
| 11 | Final audit and submission | report, screenshots, AI log, contributions, README | Every mandatory row verified or explicitly blocked |

## Immediate work order

1. Commit this baseline on a focused branch and push it through a pull request.
2. Confirm both GitHub usernames, repository access, and branch protection with the two students.
3. Choose the local Kubernetes provider with NetworkPolicy support and record the decision.
4. Define JSON schemas and API contracts before implementing service logic.
5. Implement M11 and its tests as the first substantive module.
6. Build the minimum gateway/profile/DB/cache skeleton and the first K8s health path.
7. Add one real source connector through M5 and a repeatable card ingestion path.
8. Expand to three sources, RAG evaluation and the remaining workflows.

## Evidence policy

Each phase maintains issue IDs, PRs, test output, runtime logs, screenshots and updated matrix rows.
The final report uses measured results only. A missing external credential or human review is a
documented blocker, not a reason to invent evidence.
