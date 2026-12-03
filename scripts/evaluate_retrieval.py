"""Run the committed 20-query retrieval evaluation against deterministic fixtures."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.evaluation import evaluate_retrieval, load_cases
from services.retrieval.src.hybrid import HybridRetriever

ROOT = Path(__file__).resolve().parents[1]
QUERY_FILE = ROOT / "eval" / "retrieval" / "queries.json"
REPORT_FILE = ROOT / "eval" / "retrieval" / "baseline.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=REPORT_FILE)
    args = parser.parse_args()
    cases = load_cases(QUERY_FILE)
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
    report = evaluate_retrieval(HybridRetriever(service.store), cases)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report.as_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"retrieval cases={report.total_cases} passed={report.passed_cases} gate={report.passed}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
