"""Build a deterministic M10 starter dataset and its audit report.

The generated labels are synthetic templates and are never marked as human checked. This makes the
artifact useful for pipeline development without falsely satisfying the required human-label gate.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from schemas import DimensionName

TARGET_EXAMPLES = 300
TARGET_HAND_CHECKED = 60


def build_records() -> list[dict[str, Any]]:
    dimensions = tuple(DimensionName)
    records: list[dict[str, Any]] = []
    for idea_number in range(50):
        idea_id = f"synthetic_idea_{idea_number:03d}"
        for dimension_index, dimension in enumerate(dimensions):
            score = (idea_number + dimension_index) % 6
            records.append(
                {
                    "idea_id": idea_id,
                    "idea": f"Synthetic student project {idea_number:03d}",
                    "dimension": dimension.value,
                    "score": score,
                    "confidence": 0.5,
                    "evidence_ids": [f"synthetic_evidence_{idea_number:03d}"],
                    "evidence": (
                        f"Template evidence for {dimension.value} in synthetic idea "
                        f"{idea_number:03d}."
                    ),
                    "rubric_version": "m10-dataset@v1",
                    "label_source": "synthetic_template",
                    "hand_checked": False,
                    "split": _split_for(idea_number),
                }
            )
    return records


def _split_for(idea_number: int) -> str:
    if idea_number < 40:
        return "train"
    if idea_number < 45:
        return "validation"
    return "test"


def audit_records(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(records)
    dimensions = sorted({str(row["dimension"]) for row in rows})
    score_levels = sorted({int(row["score"]) for row in rows})
    idea_splits: dict[str, set[str]] = {}
    for row in rows:
        idea_splits.setdefault(str(row["idea_id"]), set()).add(str(row["split"]))
    split_idea_overlap = sum(1 for splits in idea_splits.values() if len(splits) > 1)
    hand_checked = sum(bool(row.get("hand_checked")) for row in rows)
    return {
        "example_count": len(rows),
        "idea_count": len(idea_splits),
        "dimension_count": len(dimensions),
        "dimensions": dimensions,
        "score_levels": score_levels,
        "split_counts": dict(Counter(str(row["split"]) for row in rows)),
        "hand_checked_count": hand_checked,
        "hand_checked_target": TARGET_HAND_CHECKED,
        "split_idea_overlap_count": split_idea_overlap,
        "label_source": "synthetic_template",
        "ready_for_training": (
            len(rows) >= TARGET_EXAMPLES
            and len(dimensions) == 6
            and score_levels == list(range(6))
            and hand_checked >= TARGET_HAND_CHECKED
            and split_idea_overlap == 0
        ),
    }


def write_dataset(output: Path, audit_output: Path) -> dict[str, Any]:
    records = build_records()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    audit = audit_records(records)
    audit_output.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return audit


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, default=Path("data/evaluation/scoring_examples.jsonl")
    )
    parser.add_argument("--audit", type=Path, default=Path("data/evaluation/scoring_audit.json"))
    args = parser.parse_args()
    print(json.dumps(write_dataset(args.output, args.audit), sort_keys=True))


if __name__ == "__main__":
    main()
