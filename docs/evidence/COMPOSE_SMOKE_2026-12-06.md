# Docker Compose runtime acceptance — 2026-12-06

## Stack

`docker compose up --build --wait --wait-timeout 240 gateway collection` completed successfully.
The gateway dependency graph reached healthy status for gateway, profile, retrieval, scoring,
verdict, orchestration, collection/tool gateway, AgenticOps, PostgreSQL, and Redis.

The accepted corpus was copied into the shared retrieval volume at
`/var/lib/idea-validator/corpus/cards.jsonl`.

## Smoke harness

The first attempt from the collection image exposed a packaging defect: that image contains
`scripts/` but not the shared `schemas/` package, so the harness could not import its contracts.
The application images were not changed or weakened. The same harness was then run from a clean
Python runner attached to the Compose network:

```text
python -m scripts.smoke_core --base-url http://gateway:8000 --niche developer_tools
```

Result:

```json
{
  "approved_estimate_usd": 0.05,
  "evidence_items": 5,
  "scores": 6,
  "trace_records": 7,
  "verdict": "INSUFFICIENT_EVIDENCE"
}
```

This proves the UI/API load, registration, login, persisted profile, approval checkpoint, evidence
retrieval, six-dimensional scoring, deterministic verdict response, and retrieval/scoring/verdict
trace chain. The verdict is correctly `INSUFFICIENT_EVIDENCE` because the top-five result set did
not meet the hard independent-source/platform gate; it is not converted into a positive verdict.

The image packaging issue remains a follow-up task: the smoke harness should be runnable from a
documented test runner or an image that includes its shared contract package.
