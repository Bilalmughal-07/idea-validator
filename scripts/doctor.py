"""Baseline environment and harness checks; intentionally read-only."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    required = [
        "AGENTS.md",
        "README.md",
        "docs/requirements/TRACEABILITY_MATRIX.md",
        "docs/planning/TASK_BACKLOG.md",
        "harness/PROJECT_STATE.json",
        "harness/DEFINITION_OF_DONE.md",
    ]
    missing = [path for path in required if not (ROOT / path).exists()]
    try:
        state = json.loads((ROOT / "harness/PROJECT_STATE.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL state: {exc}")
        return 1

    if missing:
        print("FAIL missing required harness files:")
        for path in missing:
            print(f"  - {path}")
        return 1

    print(f"OK project={state['project']} phase={state['phase']} status={state['status']}")
    print(f"OK required files={len(required)}")
    for command in ("python", "git", "docker", "kubectl"):
        location = shutil.which(command)
        print(f"{'OK' if location else 'WARN'} {command}={location or 'not found'}")
    print("NOTE: optional runtime tools are reported here; implementation checks are added")
    print("      with each phase.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
