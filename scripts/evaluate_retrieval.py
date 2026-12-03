"""Run the committed 20-query retrieval evaluation against deterministic fixtures."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.corpus import CorpusIndex
from services.retrieval.src.evaluation import evaluate_retrieval, load_cases
from services.retrieval.src.hybrid import HybridRetriever

ROOT = Path(__file__).resolve().parents[1]
QUERY_FILE = ROOT / "eval" / "retrieval" / "queries.json"
BASELINE_FILE = ROOT / "eval" / "retrieval" / "baseline.json"
DEFAULT_REPORT = ROOT / "eval" / "results" / "retrieval.json"


def compare_to_baseline(report: Any, baseline: dict[str, Any]) -> dict[str, bool]:
    """Require the current run to meet or exceed the committed quality baseline."""

    checks = {
        "total_cases": report.total_cases >= int(baseline.get("total_cases", 0)),
        "passed_cases": report.passed_cases >= int(baseline.get("passed_cases", 0)),
        "citation_coverage": report.citation_coverage
        >= float(baseline.get("citation_coverage", 0.0)),
        "current_gate": report.passed,
    }
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="optional JSONL snapshot to evaluate")
    parser.add_argument("--baseline", type=Path, default=BASELINE_FILE)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    cases = load_cases(QUERY_FILE)
    if args.input:
        retriever = CorpusIndex(args.input).get()
        dataset = str(args.input)
    else:
        terms = sorted({term for case in cases for term in case.expected_terms})
        service = CardIngestionService(chunk_size=5_000)
        service.ingest(
            [
                SourceItem(
                    source="fixture",
                    external_id="evaluation-fixture",
                    title="Retrieval evaluation fixture",
                    summary="Deterministic baseline fixture",
                    url="https://example.com/retrieval-evaluation",
                    text=" ".join(terms),
                    published_at=datetime(2026, 1, 1, tzinfo=UTC),
                )
            ]
        )
        retriever = HybridRetriever(service.store)
        dataset = "deterministic-evaluation-fixture"
    report = evaluate_retrieval(retriever, cases)
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    if not isinstance(baseline, dict):
        raise ValueError("retrieval baseline must be a JSON object")
    baseline_checks = compare_to_baseline(report, baseline)
    quality_gate = all(baseline_checks.values())
    payload = report.as_dict()
    payload["dataset"] = dataset
    payload["baseline"] = {
        "path": str(args.baseline),
        "total_cases": baseline.get("total_cases"),
        "passed_cases": baseline.get("passed_cases"),
        "citation_coverage": baseline.get("citation_coverage"),
    }
    payload["quality_gate"] = {"checks": baseline_checks, "passed": quality_gate}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"retrieval cases={report.total_cases} passed={report.passed_cases} "
        f"quality_gate={quality_gate}"
    )
    return 0 if quality_gate else 1


if __name__ == "__main__":
    raise SystemExit(main())
