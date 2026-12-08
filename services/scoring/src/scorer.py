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
    prompt_version: str | None = None
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)


@dataclass(frozen=True)
class Rubric:
    name: str
    criteria: tuple[tuple[DimensionName, tuple[str, ...]], ...]


DELIVERY_TERMS = ("build", "skill", "risk", "privacy", "learn", "prototype", "time")
RUBRICS: tuple[Rubric, ...] = (
    Rubric(
        "demand",
        ((DimensionName.DEMAND_PAIN, ("problem", "pain", "need", "customer", "cost", "demand")),),
    ),
    Rubric(
        "market-fit",
        (
            (DimensionName.COMPETITION,
             ("competitor", "alternative", "market", "existing", "substitute", "crowded")),
            (DimensionName.DIFFERENTIATION,
             ("unique", "novel", "different", "gap", "advantage", "unserved")),
        ),
    ),
    Rubric(
        "feasibility",
        ((DimensionName.FEASIBILITY, DELIVERY_TERMS), (DimensionName.LEARNING, DELIVERY_TERMS)),
    ),
    Rubric("risk", ((DimensionName.RISK, DELIVERY_TERMS),)),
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
        scores_by_dimension = {score.dimension: score for result in results for score in result[0]}
        abstained_dimensions = {dimension for result in results for dimension in result[1]}
        scores = [
            scores_by_dimension[name] for name in DimensionName if name in scores_by_dimension
        ]
        abstained = [name for name in DimensionName if name in abstained_dimensions]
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
            return [], [dimension for dimension, _ in rubric.criteria]
        text = " ".join(item.quote.lower() for item in evidence)
        evidence_ids = [item.evidence_id for item in evidence]
        scores = []
        for dimension, keywords in rubric.criteria:
            matched = sum(keyword in text for keyword in keywords)
            coverage = matched / len(keywords)
            score = round(min(5.0, 1.0 + coverage * 4.0), 4)
            confidence = round(min(0.95, 0.35 + min(len(evidence), 5) * 0.08 + coverage * 0.25), 4)
            reason = f"Rubric {rubric.name} matched {matched} of {len(keywords)} evidence terms."
            scores.append(DimensionScore(
                dimension=dimension,
                score=score,
                confidence=confidence,
                evidence_ids=evidence_ids,
                features={"matched_terms": matched, "evidence_count": len(evidence)},
                reason=reason,
                rubric_version=request.rubric_version,
                model="deterministic-baseline@m9",
            ))
        return scores, []


__all__ = ["ParallelScoringService", "RUBRICS", "Rubric", "ScoringRequest", "ScoringResponse"]
