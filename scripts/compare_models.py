"""Compare base, fine-tuned and hosted scorer outputs without fabricating metrics."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

REQUIRED_MODELS = {"base", "fine_tuned", "hosted"}


def _rows(path: Path) -> list[dict[str, Any]]:
    values: list[dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{number} must contain a JSON object")
        values.append(value)
    return values


def _require(row: dict[str, Any], fields: set[str], number: int) -> None:
    missing = fields - row.keys()
    if missing:
        raise ValueError(f"comparison row {number} is missing: {', '.join(sorted(missing))}")


def compare(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise ValueError("comparison input is empty")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    paired: dict[str, dict[str, tuple[float, frozenset[str]]]] = defaultdict(dict)
    for number, row in enumerate(rows, 1):
        _require(
            row,
            {
                "case_id",
                "model",
                "expected_score",
                "predicted_score",
                "json_valid",
                "evidence_ids",
                "expected_evidence_ids",
                "predicted_evidence_ids",
                "latency_ms",
                "cost_usd",
            },
            number,
        )
        if row["model"] not in REQUIRED_MODELS:
            raise ValueError(f"comparison row {number} has unknown model")
        grouped[str(row["model"])].append(row)
        case_id = str(row["case_id"])
        model = str(row["model"])
        if model in paired[case_id]:
            raise ValueError(f"comparison case {case_id} contains duplicate {model} rows")
        paired[case_id][model] = (
            float(row["expected_score"]),
            frozenset(str(value) for value in row["expected_evidence_ids"]),
        )

    incomplete_cases = sorted(
        case_id for case_id, models in paired.items() if set(models) != REQUIRED_MODELS
    )
    inconsistent_cases = sorted(
        case_id
        for case_id, models in paired.items()
        if len(set(models.values())) > 1
    )

    metrics: dict[str, dict[str, Any]] = {}
    for model, model_rows in sorted(grouped.items()):
        valid = [
            row
            for row in model_rows
            if bool(row["json_valid"]) and row["predicted_score"] is not None
        ]
        errors = [
            abs(float(row["predicted_score"]) - float(row["expected_score"]))
            for row in valid
        ]
        citation_correct = sum(
            bool(row["predicted_evidence_ids"])
            and set(str(value) for value in row["predicted_evidence_ids"])
            <= set(str(value) for value in row["expected_evidence_ids"])
            for row in model_rows
        )
        metrics[model] = {
            "cases": len(model_rows),
            "json_valid_rate": round(
                sum(bool(row["json_valid"]) for row in model_rows) / len(model_rows), 6
            ),
            "mae": round(sum(errors) / len(errors), 6) if errors else None,
            "within_one_rate": round(sum(error <= 1.0 for error in errors) / len(errors), 6)
            if errors
            else None,
            "real_evidence_id_rate": round(citation_correct / len(model_rows), 6),
            "mean_latency_ms": round(
                sum(float(row["latency_ms"]) for row in model_rows) / len(model_rows), 4
            ),
            "mean_cost_usd": round(
                sum(float(row["cost_usd"]) for row in model_rows) / len(model_rows), 8
            ),
        }

    non_help = [row for row in rows if row.get("case_type") == "non_help"]
    non_help_case = None
    if non_help:
        fine_tuned_mae = _case_mae(non_help, "fine_tuned")
        base_mae = _case_mae(non_help, "base")
        hosted_mae = _case_mae(non_help, "hosted")
        non_help_case = {
            "case_ids": sorted({str(row["case_id"]) for row in non_help}),
            "fine_tuned_mae": fine_tuned_mae,
            "base_mae": base_mae,
            "hosted_mae": hosted_mae,
            "fine_tuning_helped": fine_tuned_mae is not None
            and base_mae is not None
            and fine_tuned_mae < base_mae,
        }
    return {
        "format": "m10-model-comparison@v1",
        "models_present": sorted(grouped),
        "case_count": len(paired),
        "incomplete_cases": incomplete_cases,
        "inconsistent_cases": inconsistent_cases,
        "comparison_complete": bool(paired)
        and not incomplete_cases
        and not inconsistent_cases,
        "metrics": metrics,
        "non_help_example": non_help_case,
    }


def _case_mae(rows: list[dict[str, Any]], model: str) -> float | None:
    values = [
        abs(float(row["predicted_score"]) - float(row["expected_score"]))
        for row in rows
        if row["model"] == model and row["json_valid"] and row["predicted_score"] is not None
    ]
    return round(sum(values) / len(values), 6) if values else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare(_rows(args.input))
    if not report["comparison_complete"]:
        raise SystemExit("comparison requires base, fine_tuned and hosted model rows")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
