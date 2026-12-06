"""Build and audit the M10 scoring dataset.

The default output remains a deterministic synthetic starter used by unit tests and pipeline
development. It is never considered training-ready. A real dataset must be supplied with
``--input`` as JSONL and may be overlaid with an independently maintained hand-check manifest.
The manifest is deliberately explicit so a generated label can never be mistaken for a human
review.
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
REQUIRED_DIMENSIONS = {dimension.value for dimension in DimensionName}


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


def _example_id(row: dict[str, Any]) -> str:
    return f"{row['idea_id']}::{row['dimension']}"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number} is not valid JSON") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line_number} must contain a JSON object")
        rows.append(value)
    return rows


def load_labeled_records(
    input_path: Path,
    checked_manifest: Path | None = None,
    excluded_idea_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Load real labels and optionally apply signed hand-check records.

    Input rows must already contain evidence IDs and a split. The optional manifest contains one
    object per checked example with ``example_id``, ``reviewer``, ``reviewed_at``, ``decision`` and
    ``notes``. It can only mark an existing row as checked; it cannot invent a label or evidence.
    """

    rows = _load_jsonl(input_path)
    excluded = excluded_idea_ids or set()
    checks: dict[str, dict[str, Any]] = {}
    if checked_manifest:
        for check in _load_jsonl(checked_manifest):
            required = {"example_id", "reviewer", "reviewed_at", "decision", "notes"}
            missing = required - check.keys()
            if missing:
                raise ValueError(
                    f"hand-check manifest entry is missing: {', '.join(sorted(missing))}"
                )
            example_id = str(check["example_id"])
            if example_id in checks:
                raise ValueError(f"duplicate hand-check entry: {example_id}")
            if not str(check["reviewer"]).strip() or not str(check["notes"]).strip():
                raise ValueError(f"hand-check entry {example_id} needs reviewer and notes")
            if check["decision"] not in {"accept", "correct", "reject"}:
                raise ValueError(f"unsupported hand-check decision for {example_id}")
            checks[example_id] = check

    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, original in enumerate(rows, start=1):
        row = dict(original)
        required = {"idea_id", "idea", "dimension", "score", "evidence_ids", "evidence", "split"}
        missing = required - row.keys()
        if missing:
            raise ValueError(f"row {index} is missing: {', '.join(sorted(missing))}")
        example_id = _example_id(row)
        if example_id in seen:
            raise ValueError(f"duplicate example: {example_id}")
        seen.add(example_id)
        if row["dimension"] not in REQUIRED_DIMENSIONS:
            raise ValueError(f"row {example_id} has an unknown dimension")
        if str(row["idea_id"]) in excluded:
            raise ValueError(
                f"verdict-evaluation idea {row['idea_id']} cannot enter the training dataset"
            )
        if not isinstance(row["score"], (int, float)) or not 0 <= row["score"] <= 5:
            raise ValueError(f"row {example_id} has a score outside 0..5")
        if not isinstance(row["evidence_ids"], list) or not row["evidence_ids"]:
            raise ValueError(f"row {example_id} must cite at least one evidence ID")
        row["example_id"] = example_id
        row["label_source"] = row.get("label_source", "human_labeled")
        row["hand_checked"] = bool(row.get("hand_checked", False))
        if example_id in checks:
            check = checks[example_id]
            row.update(
                {
                    "hand_checked": True,
                    "hand_check_reviewer": check["reviewer"],
                    "hand_checked_at": check["reviewed_at"],
                    "hand_check_decision": check["decision"],
                    "hand_check_notes": check["notes"],
                }
            )
        if row["hand_checked"] and not row.get("hand_check_reviewer"):
            raise ValueError(f"checked row {example_id} needs reviewer metadata")
        normalized.append(row)
    return normalized


def audit_records(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(records)
    dimensions = sorted({str(row["dimension"]) for row in rows})
    score_levels = sorted({int(row["score"]) for row in rows})
    idea_splits: dict[str, set[str]] = {}
    for row in rows:
        idea_splits.setdefault(str(row["idea_id"]), set()).add(str(row["split"]))
    split_idea_overlap = sum(1 for splits in idea_splits.values() if len(splits) > 1)
    hand_checked = sum(bool(row.get("hand_checked")) for row in rows)
    hand_checked_eval = sum(
        bool(row.get("hand_checked"))
        for row in rows
        if row.get("split") in {"validation", "test"}
    )
    dimension_counts = Counter(str(row["dimension"]) for row in rows)
    source_counts = Counter(str(row.get("label_source", "unknown")) for row in rows)
    evidence_backed = sum(bool(row.get("evidence_ids")) for row in rows)
    return {
        "example_count": len(rows),
        "idea_count": len(idea_splits),
        "dimension_count": len(dimensions),
        "dimensions": dimensions,
        "score_levels": score_levels,
        "split_counts": dict(Counter(str(row["split"]) for row in rows)),
        "hand_checked_count": hand_checked,
        "hand_checked_target": TARGET_HAND_CHECKED,
        "hand_checked_evaluation_count": hand_checked_eval,
        "hand_checked_by_dimension": {
            dimension: sum(
                bool(row.get("hand_checked")) for row in rows if row["dimension"] == dimension
            )
            for dimension in sorted(REQUIRED_DIMENSIONS)
        },
        "dimension_counts": dict(sorted(dimension_counts.items())),
        "source_counts": dict(sorted(source_counts.items())),
        "evidence_backed_count": evidence_backed,
        "split_idea_overlap_count": split_idea_overlap,
        "label_source": "synthetic_template"
        if source_counts == Counter({"synthetic_template": len(rows)})
        else "mixed_or_human_labeled",
        "ready_for_training": (
            len(rows) >= TARGET_EXAMPLES
            and set(dimensions) == REQUIRED_DIMENSIONS
            and score_levels == list(range(6))
            and hand_checked >= TARGET_HAND_CHECKED
            and hand_checked_eval >= TARGET_HAND_CHECKED
            and evidence_backed == len(rows)
            and split_idea_overlap == 0
            and "synthetic_template" not in source_counts
        ),
    }


def write_dataset(
    output: Path,
    audit_output: Path,
    *,
    input_path: Path | None = None,
    checked_manifest: Path | None = None,
    excluded_idea_ids: set[str] | None = None,
) -> dict[str, Any]:
    records = (
        load_labeled_records(input_path, checked_manifest, excluded_idea_ids)
        if input_path is not None
        else build_records()
    )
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
    parser.add_argument(
        "--input",
        type=Path,
        help="real labeled JSONL input; omit only for the synthetic development starter",
    )
    parser.add_argument(
        "--checked-manifest",
        type=Path,
        help="JSONL hand-check manifest to overlay on the real labeled input",
    )
    parser.add_argument(
        "--exclude-ideas",
        type=Path,
        help="newline-delimited idea IDs reserved for verdict evaluation",
    )
    args = parser.parse_args()
    if args.checked_manifest and not args.input:
        parser.error("--checked-manifest requires --input")
    excluded = (
        {
            line.strip()
            for line in args.exclude_ideas.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
        if args.exclude_ideas
        else None
    )
    print(
        json.dumps(
            write_dataset(
                args.output,
                args.audit,
                input_path=args.input,
                checked_manifest=args.checked_manifest,
                excluded_idea_ids=excluded,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
