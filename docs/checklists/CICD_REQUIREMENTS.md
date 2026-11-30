# CI/CD Requirements

- [ ] GitHub Actions triggers on every PR and runs lint, type checks, unit, UI, retrieval gate, Docker build/scan and manifest validation.
- [ ] All required PR checks are configured as required on `main`.
- [ ] Jenkins runs after merge and nightly evaluation.
- [ ] Jenkins builds/tagged images by commit SHA, pushes to registry, deploys test cluster and smoke-tests.
- [ ] Nightly job runs full evaluation against stored baseline.
- [ ] Any failure stops promotion and does not deploy a failed build.
- [ ] Rollback uses `kubectl rollout undo` and is evidenced.
