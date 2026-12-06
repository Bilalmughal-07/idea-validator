# Acceptance screenshots, 6 December 2026

GitHub, Jenkins, and Idea Validator images are browser screenshots of the running interfaces. The Kubernetes, retrieval, model comparison, trace, and metrics screenshots come from report pages rendered from captured results.

| Screenshot | Caption |
|---|---|
| [Protected main](screenshots/iv-github-main-protection.png) | The active GitHub ruleset requires pull requests and passing checks on the default branch and `dev`. |
| [Pull request checks](screenshots/iv-github-pr-required-checks.png) | PR #112 shows passing checks on the changes merged into `dev`. |
| [Merge-conflict PR](screenshots/iv-github-merge-conflict.png) | PR #76 documents the intentional conflict in `VERIFICATION_MATRIX.md` and its resolution in commit `47a9544`. |
| [Passing GitHub Actions run](screenshots/iv-github-actions-success.png) | GitHub Actions run #213 passed Python, frontend, runtime, and ten container checks. |
| [Failing GitHub Actions run](screenshots/iv-github-actions-failure.png) | GitHub Actions run #201 failed its Python quality job. |
| [Passing Jenkins run](screenshots/iv-jenkins-staging-success.png) | Local Jenkins build #4 passed staging promotion and archived registry, SHA, rollback, and evaluation evidence. |
| [Failing Jenkins run](screenshots/iv-jenkins-controlled-scan-failure.png) | Local Jenkins build #8 aborted on the controlled scan failure before registry push. |
| [Running pods](screenshots/iv-kubernetes-running-pods.png) | A live `kubectl get pods` snapshot lists all 17 staging pods as running and ready. |
| [SHA rollout](screenshots/iv-kubernetes-rollout.png) | Jenkins build #4 reports successful rollouts for all eleven application deployments at `49bd7d5`. |
| [Gateway rollback](screenshots/iv-kubernetes-rollback.png) | Jenkins rejected the deliberately unavailable gateway image, rolled back, and passed the recovery smoke check. |
| [NetworkPolicy and HPA](iv-staging-networkpolicy-hpa-2026-12-06.png) | Only M5 reached public HTTPS and the gateway grew from two to five replicas on Calico. |
| [Profile](screenshots/iv-ui-profile.png) | The staging app shows the example student's saved profile fields. |
| [Discover](screenshots/iv-ui-discover.png) | Discover returns ranked developer-tool ideas with cited sources and verdict details. |
| [Verdict card](screenshots/iv-ui-verdict.png) | A live Validate run shows the M11 verdict, confidence, gates, and evidence-backed dimension scores. |
| [Challenge](screenshots/iv-ui-challenge.png) | The challenge response defends the claim and identifies the cited evidence. |
| [What-if version 2](screenshots/iv-ui-what-if-version-2.png) | The staging app shows the original verdict and the reevaluated version-two entry. |
| [Insufficient evidence](screenshots/iv-ui-insufficient-evidence.png) | A Discover candidate fails the evidence gate because all five independent sources came from one platform. |
| [Trace](screenshots/iv-agentops-trace.png) | The staging trace records retrieval, scoring, and the verdict decision for one validation. |
| [Live metrics](screenshots/iv-agentops-metrics.png) | The staging gateway reports the observed run, trace, cost, cache, and error counters. |
| [Retrieval result](screenshots/iv-retrieval-result.png) | The on-demand Jenkins evaluation passes 20 of 20 retrieval cases with full citation coverage. |
| [Fine-tuning comparison](screenshots/iv-fine-tuning-comparison.png) | The three M10 scorers are compared on the same 60 reviewed cases, with validity and latency reported alongside score error. |

The live metrics endpoint supplies the metrics evidence. A dedicated application dashboard and a drift report screenshot remain outstanding.
