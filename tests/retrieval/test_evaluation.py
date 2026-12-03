from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from scripts.evaluate_retrieval import compare_to_baseline
from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.evaluation import evaluate_retrieval, load_cases
from services.retrieval.src.hybrid import HybridRetriever


def test_twenty_handwritten_queries_pass_with_citations() -> None:
    queries_path = Path(__file__).resolve().parents[2] / "eval" / "retrieval" / "queries.json"
    cases = load_cases(queries_path)
    terms = sorted({term for case in cases for term in case.expected_terms})
    service = CardIngestionService(chunk_size=5_000)
    service.ingest(
        [
            SourceItem(
                source="fixture",
                external_id="all-terms",
                title="Evaluation fixture",
                summary="Twenty handwritten retrieval queries",
                url="https://example.com/evaluation",
                text=" ".join(terms),
                published_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ]
    )

    report = evaluate_retrieval(HybridRetriever(service.store), cases)

    assert len(cases) == 20
    assert report.passed
    assert report.passed_cases == 20
    assert report.citation_coverage == 1.0


def test_evaluation_fails_on_a_regression_case() -> None:
    queries_path = Path(__file__).resolve().parents[2] / "eval" / "retrieval" / "queries.json"
    cases = load_cases(queries_path)
    service = CardIngestionService()

    report = evaluate_retrieval(HybridRetriever(service.store), cases)

    assert not report.passed
    assert report.passed_cases == 0


def test_evaluation_quality_gate_compares_against_committed_baseline() -> None:
    queries_path = Path(__file__).resolve().parents[2] / "eval" / "retrieval" / "queries.json"
    cases = load_cases(queries_path)
    terms = sorted({term for case in cases for term in case.expected_terms})
    service = CardIngestionService(chunk_size=5_000)
    service.ingest(
        [
            SourceItem(
                source="fixture",
                external_id="all-terms",
                title="Evaluation fixture",
                summary="Twenty handwritten retrieval queries",
                url="https://example.com/evaluation-gate",
                text=" ".join(terms),
                published_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
        ]
    )
    report = evaluate_retrieval(HybridRetriever(service.store), cases)

    passing = compare_to_baseline(
        report, {"total_cases": 20, "passed_cases": 20, "citation_coverage": 1.0}
    )
    failing = compare_to_baseline(
        report, {"total_cases": 21, "passed_cases": 20, "citation_coverage": 1.0}
    )

    assert all(passing.values())
    assert not failing["total_cases"]
