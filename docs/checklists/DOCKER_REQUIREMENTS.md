# Docker Requirements

- [ ] Each deployable module has its own Dockerfile or documented module image boundary.
- [ ] Images use pinned dependencies, multi-stage builds, `.dockerignore` and non-root runtime user.
- [ ] Images expose health/readiness endpoints and configurable service addresses.
- [ ] At least six distinct images are built and tagged with commit SHA, never only `latest`.
- [ ] CI scans images and fails on configured critical findings.
- [ ] Compose runs development dependencies; it is not presented as Kubernetes deployment.
