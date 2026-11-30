# Verdict Engine Requirements

- [ ] Six dimensions score 0-5 with confidence 0-1, features, reason, rubric version and evidence IDs.
- [ ] Evidence gate requires >=3 independent sources on >=2 platforms; failure is `INSUFFICIENT_EVIDENCE`.
- [ ] Feasibility gate checks hours and returns `NO-GO` with hours gap.
- [ ] Risk gate checks legal/safety blockers and returns named `NO-GO`.
- [ ] Duplicate gate names same-user clone and permits it only when differentiation >=3.
- [ ] Goal presets, configurable thresholds and dimension floor are versioned.
- [ ] Weighted score is scaled to 0-100; GO requires T_go and no floor breach on first five dimensions.
- [ ] T_no/T_go interval or floor breach yields PIVOT with weakest dimension; below T_no is NO-GO.
- [ ] Confidence below 0.5 yields `INSUFFICIENT_EVIDENCE`.
- [ ] Challenge, sensitivity and BORDERLINE behavior is deterministic and tested.
- [ ] What-if finds/apply a minimal change and creates a new version.
- [ ] Worked portfolio example yields 70.5 initial GO and documented sensitivity behavior.
