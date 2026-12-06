"""Compute a confusion matrix from an explicitly human-labelled verdict set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

LABELS = ("GO", "NO-GO", "PIVOT", "INSUFFICIENT_EVIDENCE")


def evaluate(rows: list[dict[str, Any]], *, minimum_cases: int = 4) -> dict[str, Any]:
    if len(rows) < minimum_cases:
        raise ValueError(f"at least {minimum_cases} human-labelled cases are required")
    matrix: dict[str, dict[str, int]] = {
        expected: {actual: 0 for actual in LABELS} for expected in LABELS
    }
    false_go: list[str] = []
    for index, row in enumerate(rows, 1):
        required = {"idea_id", "human_verdict", "system_verdict", "reviewer", "reviewed_at"}
        missing = required - row.keys()
        if missing:
            raise ValueError(f"label row {index} is missing: {', '.join(sorted(missing))}")
        if row["human_verdict"] not in LABELS or row["system_verdict"] not in LABELS:
            raise ValueError(f"label row {index} contains an unsupported verdict")
        if not str(row["reviewer"]).strip() or not str(row["reviewed_at"]).strip():
            raise ValueError(f"label row {index} needs reviewer metadata")
        expected = str(row["human_verdict"])
        actual = str(row["system_verdict"])
        matrix[expected][actual] += 1
        if expected != "GO" and actual == "GO":
            false_go.append(str(row["idea_id"]))
    return {
        "format": "human-verdict-evaluation@v1",
        "case_count": len(rows),
        "labels": list(LABELS),
        "confusion_matrix": matrix,
        "false_go_cases": sorted(false_go),
        "false_go_count": len(false_go),
        "reviewers": sorted({str(row["reviewer"]) for row in rows}),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--minimum-cases", type=int, default=4)
    args = parser.parse_args()
    rows = [
        json.loads(line)
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    report = evaluate(rows, minimum_cases=args.minimum_cases)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
