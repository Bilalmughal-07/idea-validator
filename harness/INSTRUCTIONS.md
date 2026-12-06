# Engineering Harness Instructions

## Session start

1. Read `harness/PROJECT_STATE.json`, `harness/SESSION_HANDOFF.md`, `harness/PROGRESS.md` and
   `harness/BLOCKERS.md`.
2. Run `git status --short --branch` and inspect active branches/PRs.
3. Run `make doctor` once the command exists.
4. Select the highest-priority unblocked task from `docs/planning/TASK_BACKLOG.md`.

## Required loop

For each task: requirement -> current state -> acceptance criteria -> plan -> focused branch ->
implementation -> tests -> runtime inspection -> fix/regression -> docs/evidence -> PR/review ->
matrix update.

## Autonomous fine-tuning workflow

The agent must execute the complete M10/M10t workflow locally whenever the required tools are
available. The user-provided NVIDIA GTX 1650 is the preferred local training device.

1. Run `nvidia-smi` and record the GPU, driver, VRAM, and CUDA information.
2. Verify the Python framework sees CUDA with `torch.cuda.is_available()` and record the device.
3. Build and audit at least 300 public-source training examples across all six dimensions and
   score levels. Keep the train/test split by idea and separate from the human-labelled verdict set.
4. Run the LoRA/QLoRA training script with memory-conscious settings, recording the base model,
   rank, learning rate, epochs, batch size, quantization, and validation results.
5. Start the scorer container and verify `/score`, `/health`, `/ready`, schema validation, retry,
   and hosted-model fallback behavior.
6. Run base, fine-tuned, and hosted comparisons and retain MAE, within-one, JSON validity,
   evidence-ID validity, latency, cost, and a non-help example.
7. Store model artifacts outside Git and record their digest or reproducible location.

The agent may perform all automated data preparation, training, serving, testing, and reporting.
It must not claim the required human checks, human labels, signatures, or peer reviews without
actual human action. If GPU or model access is unavailable, record the observed failure and
continue every independent task that does not depend on it.

## Command contract

The following commands are required as the repository grows. They must fail on real failures:

```text
make setup
make doctor
make dev
make lint
make typecheck
make test
make test-integration
make test-e2e
make eval-rag
make eval-agents
make eval-model
make build
make deploy
make smoke-test
make verify
make rollback
```

## Evidence locations

- Traces: `traces/*.jsonl` (local traces are ignored).
- Evaluation outputs: `eval/results/*.json`.
- Screenshots: `docs/screenshots/` with the matrix in `docs/checklists/SCREENSHOT_CHECKLIST.md`.
- Failures: `harness/FAILURE_LOG.md`.
- Human actions/blockers: `harness/BLOCKERS.md`.

Do not mark a row verified from a plan, a compile result, or an unexecuted command.
