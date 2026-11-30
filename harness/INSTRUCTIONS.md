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
