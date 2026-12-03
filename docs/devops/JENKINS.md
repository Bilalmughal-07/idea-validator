# Jenkins delivery

`Jenkinsfile` defines the delivery contract without embedding credentials or cluster-specific
values. A Jenkins job supplies the registry prefix, Kubernetes context, and a credential with the
ID `idea-validator-registry`.

The pipeline validates the repository, builds every service image with the commit SHA as the tag,
scans each image for unfixed high or critical findings, and only then permits an optional push and
staging deployment. A failed staging build or rollout attempts `kubectl rollout undo` for the
gateway deployment. The scheduled trigger runs the retrieval gate and test suite nightly.

Required live evidence before marking CD requirements verified:

- a successful post-merge build/push/deploy/smoke run;
- a scan failure that prevents promotion;
- a nightly evaluation run; and
- a failed deployment followed by a successful rollback.

The registry credential, Kubernetes context, and live logs belong in Jenkins configuration or
submission screenshots, never in Git.
