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
This fallback is tested. An optional remote M10 adapter uses `M10_SCORER_URL` and
`M10_SCORER_TIMEOUT_SECONDS` to call a separately served `/score` endpoint. It validates the
response against the existing contract and requires all six dimensions to be scored or explicitly
abstained before accepting it. `GET /model-status` distinguishes a configured remote primary from
the supported baseline-only service mode; `GET /ready` means the scoring service can serve its
baseline, not that a fine-tuned model is available.

The repository still has no human-checked dataset, trained 1B–3B LoRA/QLoRA artifact, or
base/fine-tuned/hosted comparison evidence. The adapter is a deployment boundary, not proof that
those requirements are complete.
