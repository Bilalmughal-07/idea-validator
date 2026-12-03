# M10 dataset gate

`scripts/build_finetuning_dataset.py` creates 300 reproducible starter examples from 50 distinct
ideas, covering all six dimensions and score levels 0 through 5. The split is by idea: 40 ideas for
training, 5 for validation and 5 for test. The audit records the label source and refuses to report
training readiness until at least 60 examples are genuinely hand checked.

The checked-in starter artifact is intentionally synthetic and is not a substitute for human
labels, LoRA/QLoRA training, a 1B-3B serving container, fallback behavior or the required
base/fine-tuned/hosted comparison. Those gates remain pending.

The scoring service now has an explicit model-router boundary: an unavailable or schema-invalid
primary backend falls back to the deterministic baseline and reports `fallback_used` and the reason.
This fallback is tested, but no fine-tuned primary backend is configured yet.
