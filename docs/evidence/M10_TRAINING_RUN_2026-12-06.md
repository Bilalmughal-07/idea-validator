# M10 Training Run — 2026-12-06

## Executed status

The real corpus-backed dataset passed its gate before training:

- 300 examples from 50 real corpus cards
- 60 Hanan-reviewed checks, all in validation/test
- six dimensions, score levels 0–5, evidence-backed rows
- audit: `data/evaluation/scoring_audit_real.json`
- audit result: `ready_for_training=true`

The jobs ran inside `idea-validator-m10-train:2026-12-06` with PyTorch CUDA 12.4 on:
`NVIDIA GeForce RTX 4060 Laptop GPU`.

## LoRA

- Base: `TinyLlama/TinyLlama-1.1B-Chat-v1.0`
- Parameters: 1,100,048,384
- Epochs/batch/max length: 1 / 2 / 256
- Device: CUDA
- Train loss: `1.1489951451619467`
- Eval loss: `1.2849756479263306`
- Runtime: `73.4121s`
- Adapter: `data/local/models/m10-lora/adapter_model.safetensors`
- Manifest: `data/local/models/m10-lora/training_manifest.json`
- Trainer log: `data/local/models/m10-lora/checkpoint-120/trainer_state.json`
- Adapter SHA-256: `773E8408531779BCB4C1D04A73CC49987DA710E75FD8DC3869C7A7DDACE48EE4`

## QLoRA

- Same base/data/hyperparameters, with 4-bit NF4 quantization
- Device: CUDA
- Train loss: `1.1324641942977904`
- Eval loss: `1.2691093683242798`
- Runtime: `108.6753s`
- Adapter: `data/local/models/m10-qlora/adapter_model.safetensors`
- Manifest: `data/local/models/m10-qlora/training_manifest.json`
- Trainer log: `data/local/models/m10-qlora/checkpoint-120/trainer_state.json`
- Adapter SHA-256: `C6F344BA355A196401A3F2ECC58E564D82192A56488FE2C5FB9CA2876EE66F34`

The model files remain under `data/local/` because adapter weights are intentionally ignored by
Git. The manifests and trainer-state logs preserve reproducibility metadata and hashes are recorded
above.

The repository includes copies of the executed [LoRA manifest](m10-2026-12-06/lora-training-manifest.json),
[LoRA trainer state](m10-2026-12-06/lora-trainer-state.json),
[QLoRA manifest](m10-2026-12-06/qlora-training-manifest.json), and
[QLoRA trainer state](m10-2026-12-06/qlora-trainer-state.json).
