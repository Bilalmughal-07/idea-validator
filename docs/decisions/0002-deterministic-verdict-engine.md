# ADR-0002: Deterministic verdict engine

Status: Proposed

Context: The project explicitly states that language models produce evidence-backed scores, but M11
must decide GO, PIVOT, NO-GO or INSUFFICIENT EVIDENCE using fixed rules.

Options: (1) let an LLM return the verdict, (2) use a weighted deterministic engine with gates,
thresholds, confidence and sensitivity, (3) train a classifier for the final verdict.

Decision: Implement M11 as a pure domain library/service with versioned configuration. It validates
six 0-5 scores and evidence metadata, applies the four hard gates first, computes profile-weighted
score/confidence, maps thresholds and floor breaches, then computes challenge, what-if and sensitivity
results. The service has no LLM/network dependency.

Why: It makes the output explainable, repeatable and unit-testable and directly satisfies the source
worked example. Model/provider changes cannot silently change verdict rules.

Cost/risk: We must define rounding and sensitivity redistribution precisely and test threshold edges.
Those choices will be recorded before implementation and surfaced in the report.

AI use: Drafted from the source formula; all calculations will be independently tested against the
worked example and boundary cases.
