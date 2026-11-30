# Security Requirements

- [ ] Passwords are hashed using an approved adaptive password hashing scheme; secrets are externalized.
- [ ] Sessions/tokens are secure, scoped and invalidated appropriately.
- [ ] Inputs have size, type and rate limits; error messages do not leak secrets.
- [ ] Public fetches use allow-listed domains and robots/terms/rate policies.
- [ ] Fetched text cannot override system instructions; injection blocks are traced.
- [ ] Claims require evidence IDs and are checked before display.
- [ ] Budget approval is enforced server-side, not only in the UI.
- [ ] K8s uses non-root images, Secrets, default-deny egress and only M5 internet access.
- [ ] Dependency/image scans fail on configured critical vulnerabilities.
