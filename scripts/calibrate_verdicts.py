"""Tune versioned M11 thresholds against reviewed, frozen validation inputs."""

from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from schemas import RunKind, ValidateRequest, VerdictRequest, VerdictThresholds
from scripts.evaluate_verdict_labels import LABELS, evaluate
from services.gateway.src.pipeline import (
    GatewayPipeline,
    PipelineDependencies,
    _evidence_from_retrieval,
)
from services.retrieval.src import api as retrieval_api
from services.retrieval.src.corpus import CorpusIndex
from services.scoring.src.backends import ModelRouter
from services.verdict.src.engine import VerdictEngine


def capture(rows: list[dict[str, Any]], corpus: Path) -> list[dict[str, Any]]:
    """Run the product's retrieval, baseline scorer, and verdict on every reviewed profile."""
    original = retrieval_api.corpus_index
    retrieval_api.corpus_index = CorpusIndex(corpus)
    try:
        with TestClient(retrieval_api.app) as client:
            class CorpusProvider:
                def search(self, query: str, *, top_k: int = 5) -> list[Any]:
                    response = client.post("/search", json={"query": query, "top_k": top_k})
                    return [
                        _evidence_from_retrieval(item)
                        for item in response.raise_for_status().json()["results"]
                    ]

            pipeline = GatewayPipeline(
                PipelineDependencies(CorpusProvider(), ModelRouter(), VerdictEngine()),
            )
            captured = []
            for row in rows:
                inputs: list[VerdictRequest] = []
                run = pipeline.execute(
                    RunKind.VALIDATE,
                    ValidateRequest.model_validate({
                        "idea": row["idea"], "profile": row["profile"],
                    }),
                    run_id=f"labelled-{row['idea_id']}",
                    on_verdict_input=inputs.append,
                )
                captured.append({
                    **row,
                    "request": inputs[0].model_dump(mode="json") if inputs else None,
                    "evidence": [item.model_dump(mode="json") for item in run.evidence],
                })
            return captured
    finally:
        retrieval_api.corpus_index = original


def predictions(
    rows: list[dict[str, Any]], thresholds: VerdictThresholds,
) -> list[dict[str, Any]]:
    engine = VerdictEngine()
    results = []
    for row in rows:
        request = row["request"]
        if request is None:
            decision = "INSUFFICIENT_EVIDENCE"
        else:
            payload = VerdictRequest.model_validate(request)
            decision = engine.evaluate(payload.model_copy(
                update={"thresholds": thresholds},
            )).verdict.value
        results.append({**row, "system_verdict": decision})
    return results


def objective(rows: list[dict[str, Any]]) -> tuple[int, int]:
    false_go = sum(
        row["human_verdict"] == "NO-GO" and row["system_verdict"] == "GO" for row in rows
    )
    correct = sum(row["human_verdict"] == row["system_verdict"] for row in rows)
    return false_go, -correct


def calibrate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if len({row["idea_id"] for row in rows}) != len(rows):
        raise ValueError("idea IDs must be unique across tuning and holdout")
    for row in rows:
        if row["partition"] not in {"tune", "holdout"} or row["human_verdict"] not in LABELS:
            raise ValueError("each row requires a valid partition and human verdict")
    tune = [row for row in rows if row["partition"] == "tune"]
    holdout = [row for row in rows if row["partition"] == "holdout"]
    before = VerdictThresholds()
    # Keep the starting thresholds on ties. The holdout has no role in selection.
    candidates = [before, *(
        VerdictThresholds(t_go=go, t_no=no, floor=floor)
        for go, no, floor in product((65, 70, 75), (45, 50, 55), (1, 1.5, 2))
    )]
    tune_before = predictions(tune, before)
    holdout_before = predictions(holdout, before)
    baseline_tune = evaluate(tune_before)
    baseline_holdout = evaluate(holdout_before)
    after = min(candidates, key=lambda config: objective(predictions(tune, config)))

    def cohort(
        initial: list[dict[str, Any]], original: dict[str, Any],
    ) -> dict[str, Any]:
        revised = predictions(initial, after)
        return {
            "before": original,
            "after": evaluate(revised),
            "no_go_as_go_before": objective(initial)[0],
            "no_go_as_go_after": objective(revised)[0],
            "cases": [
                {
                    "idea_id": old["idea_id"],
                    "human": old["human_verdict"],
                    "before": old["system_verdict"],
                    "after": new["system_verdict"],
                }
                for old, new in zip(initial, revised, strict=True)
            ],
        }

    return {
        "before_thresholds": before.model_dump(),
        "selected_thresholds": after.model_dump(),
        "tune": cohort(tune_before, baseline_tune),
        "holdout": cohort(holdout_before, baseline_holdout),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--captured", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [
        json.loads(line)
        for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    if args.corpus is not None:
        rows = capture(rows, args.corpus)
    if args.captured is not None:
        args.captured.parent.mkdir(parents=True, exist_ok=True)
        args.captured.write_text(
            "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8",
        )
    report = calibrate(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
