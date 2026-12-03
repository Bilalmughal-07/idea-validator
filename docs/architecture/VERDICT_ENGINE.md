# M11 Verdict Engine

The gateway chooses the Project's Startup, Portfolio, or Course Project weight preset from the
student profile before calling M11. It counts distinct cited document URLs separately from their
source platforms. Multiple passages and fragment links to the same stored document count once.
When coverage fails, the public run response gives the required minimum and the observed counts.
M11 still determines the final verdict and confidence.

## Contract

M11 accepts a `VerdictRequest` containing an idea/run identifier, profile, six validated dimension
scores, goal weights, thresholds, evidence counts, build effort, risk/duplicate facts and accepted
critic adjustments. It returns a `Verdict` with gates, explanations, weighted score, confidence,
stability, sensitivity runs and what-if proposals.

## Decision order

1. Apply only accepted challenge adjustments. Each accepted objection lowers its dimension by 0.5;
   total score reduction per dimension is capped at 1.0. Confidence reductions are clamped at zero.
2. Evidence gate: sources >=3 and platforms >=2, otherwise `INSUFFICIENT_EVIDENCE`.
3. Feasibility gate: estimated build hours <= `hours_per_week * weeks_available * team_size`,
   otherwise `NO-GO` with both values in `gate_explanations`.
4. Risk gate: a named legal/safety blocker produces `NO-GO` and preserves the blocker text.
5. Duplicate gate: a same-user duplicate fails unless Differentiation >=3, and the named product is
   preserved in the explanation.
6. Confidence is `0.7 * mean(dimension confidence) + 0.3 * min(1, sources/5)`. Below 0.5 abstains.
7. Weighted score is `sum(weight * score) / 5`, producing 0-100. GO requires `score >= T_go` and no
   floor breach in the first five dimensions. A score >= `T_no` or a floor breach yields PIVOT;
   otherwise the result is NO-GO.

## Stability and what-if

For gate-passing decisions, sensitivity runs cover each weight at +/-20% with the difference shared
proportionally across the other weights, plus +/-1 on the least-confident dimension. Any verdict flip
marks the result `BORDERLINE` and records the variant labels. A what-if search tests deterministic
half-point score increases and gate-remediation proposals; its reported verdict is recomputed rather
than asserted.

The Validate result lets a signed-in student revise an idea using one proposal. M3 persists the
new run as a child of version 1 and allocates it with a revision-checked write, so simultaneous
submissions produce one child. Retrieval and scoring run again for the revised text. M11 receives
the stable idea ID and incremented version, and alone determines the new verdict. Both versions
remain available through `GET /runs/{run_id}/versions` after owner verification at the gateway.
The proposed result is a scenario until fresh public evidence supports the revised run.

## Verification

The M11 test suite covers the worked portfolio example (70.5), evidence/feasibility/risk/duplicate
gates, low confidence, floor/PIVOT, challenge capping, what-if and the HTTP endpoint. The service
has no LLM, network or persistence dependency. Threshold/config externalization and M2 persistence
integration remain follow-up work.
