"""Deterministic M9 scorer boundary.

The service intentionally exposes a model-neutral baseline. Each of four independent rubric
workers can later be backed by M10's fine-tuned model without changing the request/response
contract. Every emitted score cites supplied evidence; a worker abstains when no evidence exists.
"""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas import DimensionName, DimensionScore, EvidenceItem, StudentProfile


class ScoringRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    idea_id: str = Field(min_length=1, max_length=128)
    run_id: str = Field(min_length=1, max_length=128)
    idea: str = Field(min_length=3, max_length=10_000)
    profile: StudentProfile
    evidence: list[EvidenceItem] = Field(default_factory=list, max_length=100)
    rubric_version: str = Field(default="m9@v1", min_length=1, max_length=128)

    @field_validator("idea")
    @classmethod
    def idea_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("idea must not be blank")
        return value


class ScoringResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idea_id: str
    run_id: str
    scores: list[DimensionScore] = Field(default_factory=list, max_length=6)
    abstained_dimensions: list[DimensionName] = Field(default_factory=list, max_length=6)
    abstention_reason: str | None = None
    rubric_versions: dict[str, str]
    backend: str = "deterministic-baseline@m9"
    fallback_used: bool = False
    fallback_reason: str | None = None


@dataclass(frozen=True)
class Rubric:
    name: str
    dimensions: tuple[DimensionName, ...]
    keywords: tuple[str, ...]


RUBRICS: tuple[Rubric, ...] = (
    Rubric(
        "demand",
        (DimensionName.DEMAND_PAIN,),
        ("problem", "pain", "need", "customer", "cost", "demand"),
    ),
    Rubric(
        "competition",
        (DimensionName.COMPETITION,),
        ("competitor", "alternative", "market", "existing", "substitute", "crowded"),
    ),
    Rubric(
        "differentiation",
        (DimensionName.DIFFERENTIATION,),
        ("unique", "novel", "different", "gap", "advantage", "unserved"),
    ),
    Rubric(
        "delivery",
        (DimensionName.FEASIBILITY, DimensionName.RISK, DimensionName.LEARNING),
        ("build", "skill", "risk", "privacy", "learn", "prototype", "time"),
    ),
)


class ParallelScoringService:
    """Run exactly four independent rubric workers with deterministic evidence features."""

    def __init__(self, rubrics: Iterable[Rubric] = RUBRICS) -> None:
        self.rubrics = tuple(rubrics)
        if len(self.rubrics) != 4:
            raise ValueError("M9 requires exactly four rubric workers")

    def score(self, request: ScoringRequest) -> ScoringResponse:
        evidence = tuple(request.evidence)
        with ThreadPoolExecutor(max_workers=4, thread_name_prefix="m9-scorer") as executor:
            futures = [
                executor.submit(self._score_rubric, rubric, request, evidence)
                for rubric in self.rubrics
            ]
            results = [future.result() for future in futures]
        scores = [score for result in results for score in result[0]]
        abstained = [dimension for result in results for dimension in result[1]]
        return ScoringResponse(
            idea_id=request.idea_id,
            run_id=request.run_id,
            scores=scores,
            abstained_dimensions=abstained,
            abstention_reason=(
                "No evidence was supplied; scorers abstained."
                if abstained
                else None
            ),
            rubric_versions={rubric.name: request.rubric_version for rubric in self.rubrics},
        )

    @staticmethod
    def _score_rubric(
        rubric: Rubric,
        request: ScoringRequest,
        evidence: tuple[EvidenceItem, ...],
    ) -> tuple[list[DimensionScore], list[DimensionName]]:
        if not evidence:
            return [], list(rubric.dimensions)
        text = " ".join(item.quote.lower() for item in evidence)
        matched = tuple(keyword for keyword in rubric.keywords if keyword in text)
        coverage = len(matched) / len(rubric.keywords)
        score = round(min(5.0, 1.0 + coverage * 4.0), 4)
        confidence = round(min(0.95, 0.35 + min(len(evidence), 5) * 0.08 + coverage * 0.25), 4)
        evidence_ids = [item.evidence_id for item in evidence]
        reason = (
            f"Rubric {rubric.name} matched {len(matched)} of {len(rubric.keywords)} "
            "evidence terms."
        )
        return [
            DimensionScore(
                dimension=dimension,
                score=score,
                confidence=confidence,
                evidence_ids=evidence_ids,
                features={"matched_terms": len(matched), "evidence_count": len(evidence)},
                reason=reason,
                rubric_version=request.rubric_version,
                model="deterministic-baseline@m9",
            )
            for dimension in rubric.dimensions
        ], []


__all__ = ["ParallelScoringService", "RUBRICS", "Rubric", "ScoringRequest", "ScoringResponse"]
