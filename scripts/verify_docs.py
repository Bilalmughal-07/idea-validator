"""Verify the documentation baseline has the required cross-references."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    state = json.loads((ROOT / "harness/PROJECT_STATE.json").read_text(encoding="utf-8"))
    matrix = (ROOT / "docs/requirements/TRACEABILITY_MATRIX.md").read_text(encoding="utf-8")
    backlog = (ROOT / "docs/planning/TASK_BACKLOG.md").read_text(encoding="utf-8")
    checks = (ROOT / "docs/checklists/MASTER_REQUIREMENTS_CHECKLIST.md").read_text(encoding="utf-8")

    failures: list[str] = []
    for source in state["authoritative_sources"]:
        if not (ROOT / source).exists() and source != "Pasted text.txt":
            failures.append(f"missing source: {source}")
    for marker, content in (
        ("U1", matrix),
        ("M11-001", matrix),
        ("M6i-001", matrix),
        ("BASE-001", backlog),
    ):
        if marker not in content:
            failures.append(f"missing marker: {marker}")
    if "U1-U10" not in checks or "M1-M14" not in checks:
        failures.append("master checklist is missing the required coverage markers")

    if failures:
        print("FAIL documentation verification")
        print("\n".join(f"  - {failure}" for failure in failures))
        return 1
    print("OK documentation baseline and state references are consistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
