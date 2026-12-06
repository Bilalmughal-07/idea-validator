# Acceptance screenshots, 6 December 2026

The screenshots are stored in the local acceptance archive. GitHub, Jenkins, and Idea Validator images are browser screenshots of the running interfaces. The Kubernetes, retrieval, model comparison, trace, and metrics screenshots come from report pages rendered from captured results.

| Screenshot | Caption |
|---|---|
| Protected main | The active GitHub ruleset requires pull requests and passing checks on the default branch and `dev`. |
| Pull request checks | PR #112 shows passing checks on the changes merged into `dev`. |
| Merge-conflict PR | PR #76 documents the intentional conflict in `VERIFICATION_MATRIX.md` and its resolution in commit `47a9544`. |
| Passing GitHub Actions run | GitHub Actions run #213 passed Python, frontend, runtime, and ten container checks. |
| Failing GitHub Actions run | GitHub Actions run #201 failed its Python quality job. |
| Passing Jenkins run | Local Jenkins build #4 passed staging promotion and archived registry, SHA, rollback, and evaluation evidence. |
| Failing Jenkins run | Local Jenkins build #8 aborted on the controlled scan failure before registry push. |
| Running pods | A live `kubectl get pods` snapshot lists all 17 staging pods as running and ready. |
| SHA rollout | Jenkins build #4 reports successful rollouts for all eleven application deployments at `49bd7d5`. |
| Gateway rollback | Jenkins rejected the deliberately unavailable gateway image, rolled back, and passed the recovery smoke check. |
| NetworkPolicy and HPA | Only M5 reached public HTTPS and the gateway grew from two to five replicas on Calico. |
| Profile | The staging app shows the example student's saved profile fields. |
| Discover | Discover returns ranked developer-tool ideas with cited sources and verdict details. |
| Verdict card | A live Validate run shows the M11 verdict, confidence, gates, and evidence-backed dimension scores. |
| Challenge | The challenge response defends the claim and identifies the cited evidence. |
| What-if version 2 | The staging app shows the original verdict and the reevaluated version-two entry. |
| Insufficient evidence | A Discover candidate fails the evidence gate because all five independent sources came from one platform. |
| Trace | The staging trace records retrieval, scoring, and the verdict decision for one validation. |
| Live metrics | The staging gateway reports the observed run, trace, cost, cache, and error counters. |
| Retrieval result | The on-demand Jenkins evaluation passes 20 of 20 retrieval cases with full citation coverage. |
| Fine-tuning comparison | The three M10 scorers are compared on the same 60 reviewed cases, with validity and latency reported alongside score error. |
| Staging metrics dashboard | The local dashboard reads live gateway counters and shows the observed validation traces. |
| Staging drift check | Two four-case validation batches measure freshness, niche coverage, and verdict distribution against the same audited corpus. |
| Jenkins timer run | Local Jenkins build #13 was started by its timer and passed the audited retrieval evaluation. |

The dashboard and drift check use the local staging environment and the controlled validation sample.
