# Backend Requirements

- [ ] Layer routes, services and repositories; keep domain logic out of HTTP handlers.
- [ ] Use typed request/response models and consistent error envelopes.
- [ ] Persist users, profiles, ideas, versions, verdicts, dimension scores, approvals, conversations and traces index.
- [ ] Orchestrator records every state/decision and reruns only changed work.
- [ ] Dependencies have bounded timeout/retry/fallback behavior.
- [ ] Database and cache readiness are reflected in `/ready`.
- [ ] Domain services are independently testable without network/model calls.
