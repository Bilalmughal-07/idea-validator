# Testing Requirements

- [ ] Unit tests cover every verdict gate, threshold edge, floor, confidence, sensitivity and what-if case.
- [ ] Schema/contract tests validate all module input/output examples.
- [ ] Component tests cover UI auth, live progress, approval, verdict, challenge and insufficient evidence.
- [ ] Integration tests cover Postgres, Redis, vector store and service contracts.
- [ ] RAG evaluation is automated with >=20 handwritten queries and regression baseline.
- [ ] Agent behavior tests replay invalid JSON, timeout, empty source and poisoned page.
- [ ] End-to-end tests cover Discover, Validate, approval, challenge, what-if, history and compare.
- [ ] Security tests cover injection, authz, rate limit, secret leakage and NetworkPolicy.
- [ ] CI executes checks and fails on meaningful assertions; no disabled mandatory test is hidden.
