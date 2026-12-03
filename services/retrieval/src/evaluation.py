"""M6 retrieval evaluation cases and deterministic regression gate."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .hybrid import EvidenceHit, HybridRetriever, RetrievalFilters


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    query: str
    expected_terms: tuple[str, ...]
    top_k: int = 5
    sources: tuple[str, ...] = ()
    niches: tuple[str, ...] = ()

    @property
    def filters(self) -> RetrievalFilters:
        return RetrievalFilters(sources=frozenset(self.sources), niches=frozenset(self.niches))


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    hit: bool
    citation_complete: bool
    result_count: int


@dataclass(frozen=True)
class RetrievalEvaluation:
    total_cases: int
    passed_cases: int
    citation_coverage: float
    passed: bool
    cases: tuple[CaseResult, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "total_cases": self.total_cases,
            "passed_cases": self.passed_cases,
            "citation_coverage": self.citation_coverage,
            "passed": self.passed,
            "cases": [asdict(case) for case in self.cases],
        }


def load_cases(path: Path) -> list[EvaluationCase]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases: list[EvaluationCase] = []
    for item in payload:
        cases.append(
            EvaluationCase(
                case_id=item["case_id"],
                query=item["query"],
                expected_terms=tuple(item["expected_terms"]),
                top_k=item.get("top_k", 5),
                sources=tuple(item.get("sources", [])),
                niches=tuple(item.get("niches", [])),
            )
        )
    if len(cases) < 20:
        raise ValueError("retrieval evaluation requires at least 20 handwritten cases")
    return cases


def evaluate_retrieval(
    retriever: HybridRetriever, cases: list[EvaluationCase]
) -> RetrievalEvaluation:
    if len(cases) < 20:
        raise ValueError("retrieval evaluation requires at least 20 cases")
    results: list[CaseResult] = []
    citation_hits = 0
    for case in cases:
        hits = retriever.search(case.query, top_k=case.top_k, filters=case.filters)
        hit = _matches_expected(hits, case.expected_terms)
        citations = bool(hits) and all(item.evidence_id and item.url for item in hits)
        citation_hits += int(citations)
        results.append(
            CaseResult(
                case_id=case.case_id,
                hit=hit,
                citation_complete=citations,
                result_count=len(hits),
            )
        )
    passed_cases = sum(int(result.hit and result.citation_complete) for result in results)
    total = len(results)
    return RetrievalEvaluation(
        total_cases=total,
        passed_cases=passed_cases,
        citation_coverage=citation_hits / total,
        passed=passed_cases == total,
        cases=tuple(results),
    )


def _matches_expected(hits: list[EvidenceHit], expected_terms: tuple[str, ...]) -> bool:
    text = " ".join(hit.text.casefold() for hit in hits)
    return bool(expected_terms) and all(term.casefold() in text for term in expected_terms)
