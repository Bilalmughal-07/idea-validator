# Guardrail and Docker verification — 2026-12-03

## Guardrail enforcement

The local guardrail and agent tests now cover:

- prompt-injection rejection on direct input and candidate debate statements;
- evidence-ID existence and claim-term checks;
- sanitization and maximum-size enforcement for cited evidence;
- deduplication of evidence IDs before the three-item debate threshold;
- explicit above-budget approval and rejection of non-finite costs;
- accepted challenge adjustments versus rejected claim removal;
- bounded debate rounds and deterministic replay digests.

The enforcement is server-side in the guardrail/debate services; no UI-only approval is trusted.

## Docker contract verification

`python scripts/verify_docker.py` passed its static checks for all six deployable services:

- dedicated Dockerfiles, pinned base-image digests, multi-stage builds and non-root runtime users;
- pinned Python requirements and repository `.dockerignore`;
- `0.0.0.0` service binding and Compose healthchecks;
- commit-SHA image tags in GitHub Actions and commit-based tags in Jenkins;
- fail-closed Trivy exit codes.

The workflow now tags images as `idea-validator-${service}:${{ github.sha }}` rather than `:ci`.

## Verification boundary

The local Docker daemon was unavailable (`docker_engine` named pipe not found), so no live image
build, container smoke test, or Trivy result is claimed. Hosted image execution remains pending
Actions quota recovery or an available Jenkins/Docker environment.
