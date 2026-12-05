# M10 Training Run — 2026-12-06

## Executed evidence

- Dataset audit: 300 examples, 50 ideas, six dimensions, score levels 0–5, and zero idea overlap
  between train/validation/test splits.
- Bilal hand-check manifest: 60/60 held-out rows, 10 per dimension, all with reviewer metadata,
  timestamps, scores and evidence-based notes. The audit reported `ready_for_training=true`.
- Base-model run: 60 held-out cases executed on CUDA.
- QLoRA run: 720 steps, three epochs, batch size 1, rank 16, learning rate `2e-4`, maximum length
  1024, TinyLlama 1.1B base model, and CUDA device.
- Training metrics: train loss `0.40534720255268947`; final validation loss `2.7200896739959717`;
  training runtime `1004.1512` seconds.
- Fine-tuned run: 60 held-out cases executed from the saved adapter.

## Local comparison readback

The executed base/fine-tuned rows currently report:

| Model | JSON-valid | MAE | Within one | Real evidence IDs | Mean latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base | 0/60 | unavailable | unavailable | 0/60 | 10048.5651 ms |
| Fine-tuned | 60/60 | 1.183333 | 66.6667% | 60/60 | 14501.8236 ms |

The base model's invalid outputs are preserved as failures; they are not coerced into scores.

## Remaining acceptance item

No hosted scorer URL is configured in this environment. Therefore hosted prediction rows, the
three-model comparison, and the required documented case where fine-tuning did not help remain
pending. No hosted score or final quality claim is fabricated.
