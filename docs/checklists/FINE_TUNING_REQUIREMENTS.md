# Fine-Tuning Requirements

- [ ] Dataset contains at least 300 idea/evidence/dimension examples across all six dimensions and score levels.
- [ ] At least 60 examples are hand-checked, marked and used for evaluation.
- [ ] Train/test split is by idea and excludes labelled verdict-evaluation ideas from training.
- [ ] LoRA/QLoRA trains a 1B-3B open model on approved free GPU resources.
- [ ] Rank, learning rate, epochs, batch size and validation observations are recorded.
- [ ] Model server exposes `/score`, `/health`, `/ready` and validates JSON.
- [ ] Invalid output retries once, then falls back to hosted model with trace.
- [ ] Base/fine-tuned/hosted comparison reports MAE, within-1, JSON validity, real evidence IDs, latency and cost.
- [ ] One case where fine-tuning did not help is documented.
