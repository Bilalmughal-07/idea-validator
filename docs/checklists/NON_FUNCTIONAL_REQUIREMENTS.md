# Non-Functional Requirements

- [ ] All service inputs/outputs validate against one versioned JSON/Pydantic schema.
- [ ] All services expose `/health` and `/ready` with dependency-aware readiness.
- [ ] Retries and timeouts are bounded and visible in traces.
- [ ] Cache keys include profile, rubric/config and relevant input versions; invalidation is tested.
- [ ] Configuration is externalized; no secrets or hard-coded localhost addresses in images.
- [ ] Services run as non-root with pinned dependencies and resource requests/limits.
- [ ] Deterministic engine is reproducible for identical versioned input.
- [ ] All measured performance/evaluation claims have stored results and commands.
- [ ] UI and API errors are actionable and do not disclose secrets.
