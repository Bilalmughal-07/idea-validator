# M10 model comparison — 2026-12-06

## Local held-out evaluation

The evaluator ran 60 validation/test rows against the base TinyLlama model and the LoRA adapter.
Raw rows are retained at `data/local/eval/m10_base_finetuned_rows.jsonl`; the reproducible local
report is `data/local/eval/m10_local_comparison.json`.

| Model | Cases | JSON-valid | MAE | Within one | Evidence ID rate | Mean latency |
|---|---:|---:|---:|---:|---:|---:|
| Base | 60 | 0.000000 | N/A | N/A | 0.000000 | 1995.4028 ms |
| Fine-tuned LoRA | 60 | 1.000000 | 1.079363 | 0.866667 | 1.000000 | 3143.4905 ms |

The base model emitted no valid JSON rows for this prompt contract. The fine-tuned adapter emitted
valid JSON and cited the supplied evidence IDs for every row.

## Hosted model boundary

The hosted comparison row set was not executed because this environment has no
`M10_HOSTED_SCORER_URL` or hosted scorer credential configured. No local model was relabeled as
hosted, and therefore the repository's strict three-way comparison remains incomplete until the
user supplies an HTTPS hosted scorer endpoint/token or connects the hosted runtime.
