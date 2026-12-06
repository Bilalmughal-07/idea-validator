# Jenkins delivery

`Jenkinsfile` builds and scans the commit checked out by Jenkins. Configure a Linux agent with
Python, the repository dependencies, Node.js, Docker, Trivy, `kubectl`, a staging-only kubeconfig, and the
registry credential `idea-validator-registry`. Set `IV_STAGING_CONTEXT` and
`IV_STAGING_SMOKE_NICHE` on the agent. Provision the `idea-validator` namespace and its
`idea-validator-secrets` Secret in staging. The staging corpus must cover the configured smoke
niche, and staging nodes must already be authorized to pull from the configured registry.

Set `REGISTRY` to the registry host and repository prefix, `PUSH_IMAGES` to true, and `DEPLOY_ENV`
to `staging` to deploy after a successful scan. The release renderer uses the SHA tag on every
application Deployment and CronJob. M5 reuses the collection image. The staging deployer preserves
the provisioned Secret, waits for PostgreSQL and Redis, and runs the checked-in SQL migrations.
It waits for each application rollout and uses the gateway to verify authentication, profile,
approval, retrieval, verdict, and trace before applying the CronJob templates. A failed application
rollout or smoke restores each previous Deployment revision. First-release Deployments created by
the failed attempt are removed. Database migrations and platform infrastructure are forward-only.
The scheduled Jenkins trigger runs the retrieval gate and test suite nightly and archives the
retrieval result and test report.

Required live evidence before marking CD requirements verified:

- a successful post-merge build/push/deploy/smoke run;
- a scan failure that prevents promotion;
- a nightly evaluation run; and
- a failed deployment followed by a successful rollback.

Keep registry credentials and the staging kubeconfig in Jenkins configuration. Record secret-free
job URLs and outcomes with the project evidence.
