# M10 dataset gate

For the optional Kubernetes hosted fallback, configure the existing staging namespace with a
`hosted-scoring` Secret containing `GROQ_API_KEY` and a random `M10_HOSTED_SCORER_TOKEN`.
Only tool-gateway receives the provider key. The scorer sends its bounded fallback request to
the internal M5 service and validates dimension coverage and citation IDs before using it.
M5 uses a fixed Groq endpoint, omits student identity and forwards only bounded idea text,
profile constraints and public excerpts. Enable this option only where hosted inference is
approved. With no Secret, the scorer continues to use its deterministic fallback.

`scripts/build_finetuning_dataset.py` supports two modes. With no `--input`, it creates 300
reproducible synthetic starter examples from 50 distinct ideas for pipeline tests only. With
`--input`, it loads real evidence-backed JSONL labels and can apply an explicit hand-check manifest:

```text
python -m scripts.build_finetuning_dataset \
  --input data/evaluation/real_labels.jsonl \
  --checked-manifest data/evaluation/hand_checks.jsonl \
  --output data/evaluation/scoring_examples.jsonl \
  --audit data/evaluation/scoring_audit.json
```

The split is by idea and the audit records dimension coverage, score-level coverage, evidence
coverage, source provenance and hand-check metadata. Pass `--exclude-ideas` with the IDs reserved
for labelled verdict evaluation; those ideas are rejected before writing the training artifact. It
refuses to report training readiness until at least 300 real examples and 60 explicit hand checks
in validation/test are present.

The checked-in starter artifact is intentionally synthetic and is not a substitute for human
labels. The hand-check manifest must be maintained by the designated reviewer; generated or
AI-written labels do not satisfy that gate.

The scoring service has an explicit model-router boundary: an unavailable or schema-invalid local
LoRA primary retries once, then falls back to an optional hosted scorer, and finally to the
deterministic baseline. Each response reports `fallback_used` and the failure reason. The local
adapter is configured with `M10_MODEL_PATH` and `M10_BASE_MODEL`; remote primary and hosted fallback
adapters use `M10_SCORER_URL` and `M10_HOSTED_SCORER_URL`. All model responses are validated against
the shared contract and may cite only evidence IDs in the request. `GET /model-status` distinguishes
local, remote, hosted and baseline modes. `services/scoring/Dockerfile.ml` is the model-serving image
boundary and expects the trained adapter to be mounted at `/models/adapter`.

Training is executable with `python -m scripts.train_lora` after installing `requirements-ml.txt`.
The script requires a passing dataset audit, validates the base model is in the required 1B–3B
range, records LoRA/QLoRA hyperparameters and device information, and writes a training manifest.

The current branch contains the dataset gate, training command, local model adapter, fallback
router, tests and model-serving image boundary. The 2026-12-06 local run now records 60 Hanan
checks, a passing 300-example corpus audit, LoRA and QLoRA CUDA artifacts, and a base/fine-tuned
held-out comparison in `docs/evidence/M10_TRAINING_RUN_2026-12-06.md`. The offline Groq run completes
the three-way comparison on 60 cases in `docs/evidence/M10_MODEL_COMPARISON_2026-12-06.md`.
