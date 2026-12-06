# Hanan remaining implementation evidence — 2026-12-05

## Implemented boundaries

- M9 scorer integration remains deterministic, parallel and evidence-citing; the backlog now marks
  the code boundary implemented while final integrated evidence remains separate.
- M10-003 adds an executed-row-only comparison report for base, fine-tuned and hosted models with
  MAE, within-one accuracy, JSON validity, evidence-ID correctness, latency, cost and a recorded
  non-help case.
- M13 exposes persisted trace replay outputs and adds a scheduled behavior/drift evaluator covering
  timeout/retry bounds, budget stopping and drift distribution checks.
- EVAL-001 adds a fail-closed confusion-matrix evaluator that requires explicit reviewer metadata
  and records false-GO cases.
- Existing M3, Discover, Validate, challenge, what-if and UI boundaries are covered by the current
  gateway/orchestration implementation and regression tests; their live/runtime evidence remains
  an acceptance gate.

## Local verification

- Focused AgenticOps, scoring, comparison and verdict-label tests: 37 passed.
- Ruff checks for the affected scripts, services and tests: passed.
- Behavior evaluator executed successfully with timeout, budget and drift checks all true.

## Still external or evidence-gated

No human verdict labels, trained model outputs, base/fine-tuned/hosted comparison rows, live UI
screenshots, hosted runtime, scheduled Jenkins run or genuine cross-member review is claimed here.
Those artifacts must be produced from real inputs and recorded separately.
