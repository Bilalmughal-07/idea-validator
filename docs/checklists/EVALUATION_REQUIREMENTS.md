# Evaluation Requirements

- [ ] Human-labelled ideas include clear GO, clear NO-GO, borderline and thin-evidence cases.
- [ ] Labelling process records who labelled what and resolves disagreements.
- [ ] Verdict confusion matrix is measured before and after tuning.
- [ ] False GO on human NO-GO is reported separately and treated as the more serious error.
- [ ] Tuning does not use the labelled set as model training data.
- [ ] RAG results include query set, metrics, baseline and regression threshold.
- [ ] Model results include required accuracy/format/real-evidence/latency/cost metrics.
- [ ] Agent behavior and drift results run from a repeatable harness and nightly job.
