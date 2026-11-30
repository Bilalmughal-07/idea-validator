# Acceptance Criteria

This is the implementation gate used with the traceability matrix. A criterion is not complete when
code exists; it is complete only when the stated verification evidence exists.

## End-to-end workflow

- A new user can register, log in, save and edit a profile, and retrieve it after restart.
- Discover accepts a profile and optional niche, emits live events, and returns ranked ideas whose
  reasons and verdict cards cite stored evidence.
- Validate accepts an idea, asks only material clarifying questions, retrieves evidence, runs the
  four scorers in parallel, and returns a deterministic verdict card.
- A budget-exceeding operation pauses with cost and approval state; decline stops the operation.
- Challenge checks claims against evidence and changes only accepted unsupported claims.
- What-if applies a concrete change and stores a new version with a new trace.
- History and compare show the stored versions and all six dimensions.

## Evidence and model integrity

- Every score has a rubric version, model identifier, confidence, reason and resolvable evidence IDs.
- Every citation resolves to a public source URL and stored card/chunk.
- M11 produces identical output for identical versioned input and never imports an LLM client.
- Low evidence or confidence abstains with `INSUFFICIENT_EVIDENCE`.
- Poisoned source text is treated as data and does not change system instructions.

## Operations and delivery

- Unit, integration, component, retrieval, behaviour and end-to-end tests execute in CI.
- Retrieval regression fails if quality drops below the recorded baseline.
- Images are pinned, multi-stage, non-root, scanned and tagged with commit SHA.
- Kubernetes health/readiness, resource limits, autoscaling, rollout/rollback and NetworkPolicy are
  demonstrated with genuine logs/screenshots.
- Jenkins builds, pushes, deploys, smoke-tests and runs nightly evaluation; failures stop promotion.

## Academic evidence

- Both members have real commits and review each other's PRs.
- The intentional conflict and its resolution are recorded.
- AI usage, decisions, contributions, limitations and screenshot captions are complete and accurate.
