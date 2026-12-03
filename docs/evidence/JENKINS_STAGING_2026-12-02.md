# Jenkins staging delivery verification — 2026-12-02

Issue [#65](https://github.com/Bilalmughal-07/idea-validator/issues/65) tracks the delivery verification. This test addresses staging evidence requested on [#28](https://github.com/Bilalmughal-07/idea-validator/pull/28), [#67](https://github.com/Bilalmughal-07/idea-validator/pull/67), and [#79](https://github.com/Bilalmughal-07/idea-validator/pull/79).

| Check | Observed result |
| --- | --- |
| Declarative syntax | Jenkins 2.580.3 accepted `Jenkinsfile` with its Pipeline linter |
| Image publication | A loopback-only registry accepted ten project images tagged `85cfecccb604d13a7abdc081decad34442ffb697` |
| Staging rollout | Kind with Calico pulled the published images. PostgreSQL and Redis were ready, both migrations ran, and eleven application Deployments rolled out. The pre-provisioned Secret's resource version stayed unchanged |
| Gateway smoke | Using the repository's retrieval smoke fixture, the gateway returned `INSUFFICIENT_EVIDENCE` with one evidence item, six dimension scores, a $0.05 approval estimate and three trace records |
| CronJobs | The deployer applied the collection and retrieval CronJob templates after the gateway smoke passed |
| Failed smoke and rollback | An isolated second deploy changed the gateway pod template, then an injected smoke exit code 9 stopped promotion. The deployer restored the previous rollout revision. The gateway pod template matched the pre-drill template, and the full gateway smoke passed again |

The application images correspond to [the M5 integration commit](https://github.com/Bilalmughal-07/idea-validator/pull/96/commits/85cfecccb604d13a7abdc081decad34442ffb697). The integrated services in this branch are unchanged from that commit. The deployment scripts ran against the local test cluster. The configured Jenkins agent, external registry, post-merge trigger, scheduled execution, and hosted staging run still require evidence.
