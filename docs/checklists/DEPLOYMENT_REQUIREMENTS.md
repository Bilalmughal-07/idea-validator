# Deployment Requirements

- [ ] Selected local cluster/CNI enforces NetworkPolicy and the choice is documented.
- [ ] Deployment starts from a clean checkout using README commands and environment templates.
- [ ] Smoke tests exercise health, readiness, auth, Discover and Validate.
- [ ] `kubectl get`, logs, describe, top, rollout status and rollback evidence is recorded.
- [ ] Resource requests/limits are based on measurements and updated after observation.
- [ ] Bad image rollout is rolled back and service health is restored.
- [ ] Non-M5 external access fails; M5 external access succeeds through the policy.
