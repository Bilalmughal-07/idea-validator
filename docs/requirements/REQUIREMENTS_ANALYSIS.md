# Requirements Analysis

## Source authority

This analysis is based on the complete six-page `Project.pdf`, the complete eight-page
`Project_Guide.pdf`, and the supplied master prompt. The PDFs define the product requirements,
minimums, interfaces and submission evidence. The master prompt defines the required autonomous
engineering harness, traceability, loop engineering and completion discipline.

## Project objective

Build a production-oriented, end-to-end AI system that helps a student discover project/startup
ideas and validate an idea using public evidence, profile-aware scoring and deterministic verdicts.
The product must expose a web interface, multi-agent workflows, a searchable knowledge base, a
fine-tuned scoring model, observability/evaluation, and a complete delivery path to Kubernetes.

## Mandatory user capabilities

| ID | Capability | Acceptance summary |
|---|---|---|
| U1 | Signup, login, profile | Profile is persisted, editable, and changes recommendations. |
| U2 | Discover | Ranked ideas are returned with a verdict and short reason. |
| U3 | Live agent activity | Running agent, tool calls and spend are visible as they happen. |
| U4 | Expensive-step approval | Cost is stated and execution waits for approval/decline above budget. |
| U5 | Validate with clarification | Only result-changing questions are asked; a verdict card follows. |
| U6 | Verdict card | Shows verdict, gates, six evidence-linked scores, weights, confidence and stability. |
| U7 | What would make this GO | Concrete change can be applied and a new version is computed. |
| U8 | Challenge | Critic checks a claim against evidence and keeps/removes it. |
| U9 | History and comparison | Versions/history are listed and ideas compare on all six dimensions. |
| U10 | Insufficient evidence | Missing evidence is explained; the system does not guess. |

## Architectural requirements

The architecture contains modules M1-M14, each as a deployable unit or a documented deployable
group. M1 is the only public entrance. M3 orchestrates state-machine workflows. M4 collects from
at least three public sources through M5. M5 is the only internet exit. M6/M6i provide the RAG
knowledge base and ingestion. M7 analyzes niches/trends. M8 generates and debates ideas. M9
produces four evidence-backed dimension scores. M10 serves a fine-tuned scorer. M11 deterministically
computes the verdict. M12 handles claims, injections and approvals. M13 traces, budgets and
evaluates agents. M14 provides GitHub, CI/CD, containers and Kubernetes.

## Verdict requirements

Each dimension is scored 0-5 with confidence 0-1 and evidence IDs:

1. Demand and pain.
2. Competition.
3. Differentiation.
4. Feasibility for this student.
5. Risk.
6. Learning and portfolio value.

Hard gates run before weighted scoring:

- Evidence: at least three independent sources on at least two platforms, otherwise
  `INSUFFICIENT_EVIDENCE`.
- Feasibility: effort fits the student's hours, otherwise `NO-GO` with the gap.
- Risk: no legal or safety blocker, otherwise `NO-GO` with the named blocker.
- Duplicate: no same-user clone unless Differentiation is at least 3, otherwise `NO-GO` with the
  existing product named.

Starting goal weights are Startup 25/20/20/15/15/5, Portfolio 15/15/15/25/10/20, and Course
Project 10/10/15/35/10/20 for demand/competition/differentiation/feasibility/risk/learning.
Starting thresholds are `T_go=70`, `T_no=50`, and floor `1.5`. Confidence is
`0.7 * mean(confidence) + 0.3 * min(1, sources/5)`, with confidence below 0.5 abstaining.
Scores and thresholds are configurable and versioned; the final verdict remains code-only.

Challenge adjustments lower an accepted objection's matching score by 0.5, capped at 1.0, and
confidence by 0.1. Sensitivity varies weights by +/-20% and the least-confident score by one point;
any verdict flip yields `BORDERLINE` with the flip explanation. What-if changes create a new version.

## Quantitative minimums

- Group size: 2 students.
- At least 3 public data platforms.
- At least 1,500 unique idea cards.
- At least 20 handwritten retrieval queries.
- At least 300 fine-tuning examples covering all dimensions and score levels.
- At least 60 examples checked by hand.
- Fine-tuned open model in the 1B-3B range using LoRA or QLoRA.
- Base, fine-tuned and hosted model comparison.
- At least 3 design decision records.
- Report: at most 10 pages, excluding screenshots.
- At least 6 distinct Docker images, with one deployable unit per module boundary as documented.
- GitHub Actions on every pull request; Jenkins after merge and nightly.
- Genuine peer review, protected `main`, intentional merge conflict, rollout and rollback evidence.

## Data and ethics

Use official APIs first, obey terms and `robots.txt`, rate limits, caching, backoff and a clear
User-Agent. Store only the public information needed for an idea card, retain source URLs and dates,
and keep a snapshot. Treat fetched text as hostile data and strip model-directed instructions.
Never commit credentials or claim fabricated collection/evaluation results.

## Interfaces that must exist

Public M1 capabilities include auth, profile, discover/validate, run status and SSE/WebSocket events,
answers/approvals, challenge/what-if, ideas/history/versions/compare, and metrics. Internal
capabilities include M5 fetch, M6 search, M10 score, M11 verdict/what-if, M12 claim check, and M13
trace/read. Every service exposes `/health` and `/ready`.

## Delivery and submission evidence

The repository must contain source, schemas, docs, rubrics, evaluation data/results, fine-tuning data
and scripts, Dockerfiles, Compose, GitHub Actions, Jenkinsfile, Kubernetes manifests, README, AI log,
contribution table and at least three decision records. The final report and screenshots must cover
GitHub collaboration, both green/failing CI systems, Kubernetes operations and NetworkPolicy, UI
workflows, traces/dashboard/drift, retrieval and fine-tuning comparison.

## Ambiguities and decisions

| Topic | Decision | Rationale/status |
|---|---|---|
| Hanan username spelling | Use the verified credential `ranahananshafique`; master prompt contains `rananhananshafique` once. | Verify with Hanan before final contribution table. |
| Empty GitHub repository | Treat local PDFs as authoritative and establish the baseline locally before the first push. | Verified: GitHub metadata reports empty repository. |
| Service grouping | Keep module boundaries explicit and deployable; group only where contracts and evidence remain clear. | Provisional architecture decision. |
| Vector store | Use a dedicated vector-store service in the deployment model, with Postgres for relational application/KB metadata. | Aligns with the architecture figure and stateful workload requirement. |
| Hosted model | Keep provider behind M10 interface and environment configuration. | Avoids committing or assuming a provider credential. |
