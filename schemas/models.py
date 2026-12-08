"""Pydantic contracts based on the Project Guide's minimum JSON formats.

The models are intentionally strict at module boundaries. New fields require a contract decision
instead of silently passing through an agent or service.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator


def utc_now() -> datetime:
    return datetime.now(UTC)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Goal(StrEnum):
    STARTUP = "startup"
    PORTFOLIO = "portfolio"
    COURSE_PROJECT = "course_project"


class ComputeAvailability(StrEnum):
    LAPTOP = "laptop"
    FREE_GPU = "free_gpu"
    PAID = "paid"


class CardStage(StrEnum):
    LAUNCHED = "launched"
    SEED = "seed"
    GROWTH = "growth"
    UNKNOWN = "unknown"


class DimensionName(StrEnum):
    DEMAND_PAIN = "demand_pain"
    COMPETITION = "competition"
    DIFFERENTIATION = "differentiation"
    FEASIBILITY = "feasibility"
    RISK = "risk"
    LEARNING = "learning"


class VerdictLabel(StrEnum):
    GO = "GO"
    PIVOT = "PIVOT"
    NO_GO = "NO-GO"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class GateResult(StrEnum):
    PASS = "pass"
    FAIL = "fail"


class RunKind(StrEnum):
    DISCOVER = "discover"
    VALIDATE = "validate"


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_FOR_ANSWER = "waiting_for_answer"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RunEventKind(StrEnum):
    RUN_STARTED = "run_started"
    AGENT_STARTED = "agent_started"
    TOOL_CALL = "tool_call"
    CLARIFICATION_REQUIRED = "clarification_required"
    CLARIFICATION_RECEIVED = "clarification_received"
    APPROVAL_REQUIRED = "approval_required"
    AGENT_COMPLETED = "agent_completed"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"
    RUN_CANCELLED = "run_cancelled"


class TraceKind(StrEnum):
    TOOL_CALL = "tool_call"
    LLM_CALL = "llm_call"
    DECISION = "decision"


class ApprovalDecision(StrEnum):
    APPROVE = "approve"
    DECLINE = "decline"


class StudentProfile(StrictModel):
    user_id: str = Field(min_length=1, max_length=128)
    skills: list[str] = Field(min_length=1, max_length=50)
    hours_per_week: int = Field(ge=1, le=168)
    weeks_available: int = Field(ge=1, le=520)
    team_size: int = Field(ge=1, le=100)
    compute: ComputeAvailability
    goal: Goal
    interests: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("skills", "interests")
    @classmethod
    def non_empty_values(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("list values must not be empty")
        return cleaned


class RegisterRequest(StrictModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=320)
    password: str = Field(min_length=12, max_length=256)


class LoginRequest(StrictModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=320)
    password: str = Field(min_length=1, max_length=256)


class ProfileUpdateRequest(StrictModel):
    skills: list[str] = Field(min_length=1, max_length=50)
    hours_per_week: int = Field(ge=1, le=168)
    weeks_available: int = Field(ge=1, le=520)
    team_size: int = Field(ge=1, le=100)
    compute: ComputeAvailability
    goal: Goal
    interests: list[str] = Field(default_factory=list, max_length=50)

    @field_validator("skills", "interests")
    @classmethod
    def non_empty_values(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("list values must not be empty")
        return cleaned


class UserResponse(StrictModel):
    user_id: str = Field(min_length=1, max_length=128)
    email: str = Field(min_length=3, max_length=320)
    created_at: datetime


class TokenResponse(StrictModel):
    access_token: str = Field(min_length=1)
    token_type: str = "bearer"
    user: UserResponse


class IdeaCard(StrictModel):
    id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=2_000)
    problem: str = Field(min_length=1, max_length=10_000)
    customer: str = Field(min_length=1, max_length=1_000)
    niche_tags: list[str] = Field(min_length=1, max_length=50)
    stage: CardStage = CardStage.UNKNOWN
    funding_usd: float | None = Field(default=None, ge=0)
    source: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    published_at: datetime | None = None
    fetched_at: datetime
    text: str = Field(min_length=1, max_length=100_000)


class EvidenceItem(StrictModel):
    evidence_id: str = Field(min_length=1, max_length=256)
    card_id: str = Field(min_length=1, max_length=128)
    quote: str = Field(min_length=1, max_length=5_000)
    source: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    retrieved_at: datetime


class DimensionScore(StrictModel):
    dimension: DimensionName
    score: float = Field(ge=0, le=5)
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str] = Field(min_length=1, max_length=100)
    features: dict[str, float | int | str | bool] = Field(default_factory=dict)
    reason: str = Field(min_length=1, max_length=5_000)
    rubric_version: str = Field(min_length=1, max_length=128)
    model: str = Field(min_length=1, max_length=128)

    @field_validator("evidence_ids")
    @classmethod
    def evidence_ids_must_be_non_empty(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("evidence_ids must contain non-empty IDs")
        return values


class ChallengeAdjustment(StrictModel):
    dimension: DimensionName
    score_reduction: float = Field(ge=0, le=0.5)
    confidence_reduction: float = Field(ge=0, le=0.1)


class ChallengeRequest(StrictModel):
    dimension: DimensionName
    claim: str = Field(min_length=1, max_length=5_000)
    evidence: dict[str, str] = Field(default_factory=dict, max_length=100)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("claim")
    @classmethod
    def claim_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("claim must not be blank")
        return value


class ChallengeResponse(StrictModel):
    claim: str
    dimension: DimensionName
    accepted: bool
    action: Literal["keep", "remove"]
    evidence_ids: tuple[str, ...]
    missing_terms: tuple[str, ...]
    reason: str
    adjustment: ChallengeAdjustment | None = None


class VerdictWeights(StrictModel):
    demand_pain: float = Field(ge=0)
    competition: float = Field(ge=0)
    differentiation: float = Field(ge=0)
    feasibility: float = Field(ge=0)
    risk: float = Field(ge=0)
    learning: float = Field(ge=0)

    @model_validator(mode="after")
    def weights_must_sum_to_100(self) -> Self:
        if abs(sum(self.model_dump().values()) - 100) > 1e-6:
            raise ValueError("verdict weights must sum to 100")
        return self


class VerdictThresholds(StrictModel):
    t_go: float = Field(default=70, ge=0, le=100)
    t_no: float = Field(default=50, ge=0, le=100)
    floor: float = Field(default=1.5, ge=0, le=5)
    min_confidence: float = Field(default=0.5, ge=0, le=1)
    min_evidence_sources: int = Field(default=3, ge=1, le=5)
    min_evidence_platforms: int = Field(default=2, ge=1, le=5)
    duplicate_min_differentiation: float = Field(default=3.0, ge=0, le=5)

    @model_validator(mode="after")
    def thresholds_must_be_ordered(self) -> Self:
        if self.t_no > self.t_go:
            raise ValueError("t_no must not exceed t_go")
        if self.min_evidence_platforms > self.min_evidence_sources:
            raise ValueError("min_evidence_platforms must not exceed min_evidence_sources")
        return self


class VerdictGates(StrictModel):
    evidence: GateResult
    feasibility: GateResult
    risk: GateResult
    duplicate: GateResult


class WhatWouldMakeGo(StrictModel):
    change: str = Field(min_length=1, max_length=2_000)
    new_score: float = Field(ge=0, le=100)
    new_verdict: VerdictLabel


class SensitivityReport(StrictModel):
    runs: int = Field(ge=0)
    flipped: int = Field(ge=0)
    flips: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def flipped_cannot_exceed_runs(self) -> Self:
        if self.flipped > self.runs:
            raise ValueError("flipped cannot exceed runs")
        return self


class Verdict(StrictModel):
    idea_id: str = Field(min_length=1, max_length=128)
    version: int = Field(ge=1)
    run_id: str = Field(min_length=1, max_length=128)
    verdict: VerdictLabel
    stability: str = Field(pattern="^(STABLE|BORDERLINE)$")
    score: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    gates: VerdictGates
    gate_explanations: dict[str, str] = Field(default_factory=dict)
    weights: VerdictWeights
    thresholds: VerdictThresholds
    scores: list[DimensionScore] = Field(min_length=6, max_length=6)
    weakest_dimension: DimensionName | None = None
    what_would_make_go: list[WhatWouldMakeGo] = Field(default_factory=list)
    sensitivity: SensitivityReport
    versions: dict[str, str] = Field(min_length=1)

    @model_validator(mode="after")
    def scores_must_cover_each_dimension(self) -> Self:
        names = [score.dimension for score in self.scores]
        expected = set(DimensionName)
        if set(names) != expected or len(names) != len(expected):
            raise ValueError("scores must contain each of the six dimensions exactly once")
        return self


class VerdictRequest(StrictModel):
    idea_id: str = Field(min_length=1, max_length=128)
    version: int = Field(default=1, ge=1)
    run_id: str = Field(min_length=1, max_length=128)
    profile: StudentProfile
    scores: list[DimensionScore] = Field(min_length=6, max_length=6)
    weights: VerdictWeights
    thresholds: VerdictThresholds = Field(default_factory=VerdictThresholds)
    evidence_sources: int = Field(ge=0)
    evidence_platforms: int = Field(ge=0)
    estimated_build_hours: float = Field(ge=0)
    risk_blocker: str | None = Field(default=None, max_length=2_000)
    same_user_duplicate: bool = False
    duplicate_product: str | None = Field(default=None, max_length=2_000)
    accepted_challenges: list[ChallengeAdjustment] = Field(default_factory=list, max_length=100)
    engine_version: str = Field(default="m11@v1", min_length=1, max_length=128)

    @model_validator(mode="after")
    def scores_must_cover_each_dimension(self) -> Self:
        names = [score.dimension for score in self.scores]
        expected = set(DimensionName)
        if set(names) != expected or len(names) != len(expected):
            raise ValueError("scores must contain each of the six dimensions exactly once")
        return self


class DiscoverRequest(StrictModel):
    profile: StudentProfile
    niche: str | None = Field(default=None, max_length=200)
    deep_search: bool = False
    live_events: bool = False
    owner_id: str | None = Field(default=None, max_length=128)


class ValidateRequest(StrictModel):
    profile: StudentProfile
    idea: str = Field(min_length=3, max_length=10_000)
    estimated_build_hours: float | None = Field(default=None, gt=0, le=100_000)
    risk_blocker: str | None = Field(default=None, min_length=3, max_length=500)
    duplicate_product: str | None = Field(default=None, min_length=2, max_length=200)
    idea_card_id: str | None = Field(default=None, max_length=128)
    version: int = Field(default=1, ge=1)
    owner_id: str | None = Field(default=None, max_length=128)
    deep_search: bool = False
    live_events: bool = False


class ApprovalRequest(StrictModel):
    decision: ApprovalDecision


class ClarificationAnswer(StrictModel):
    audience: str = Field(min_length=3, max_length=100)
    problem: str = Field(min_length=5, max_length=250)


class WhatIfApplication(StrictModel):
    proposal_index: int = Field(ge=0)
    revised_idea: str = Field(min_length=3, max_length=10_000)
    estimated_build_hours: float | None = Field(default=None, gt=0, le=100_000)


class HealthResponse(StrictModel):
    service: str
    status: str
    version: str
    checked_at: datetime = Field(default_factory=utc_now)


class RunStartedResponse(StrictModel):
    run_id: str = Field(default_factory=lambda: f"run_{uuid4().hex[:12]}")
    kind: RunKind
    status: RunStatus = RunStatus.QUEUED
    created_at: datetime = Field(default_factory=utc_now)


class RunEvent(StrictModel):
    sequence: int = Field(ge=1)
    run_id: str = Field(min_length=1, max_length=128)
    kind: RunEventKind
    message: str = Field(min_length=1, max_length=2_000)
    agent: str | None = Field(default=None, max_length=128)
    tool: str | None = Field(default=None, max_length=128)
    cost_usd: float = Field(default=0, ge=0)
    occurred_at: datetime = Field(default_factory=utc_now)


class CandidateResult(StrictModel):
    """A ranked hypothesis returned by the gateway pipeline."""

    idea_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=2_000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)
    rank: int = Field(ge=1)
    score: float | None = Field(default=None, ge=0, le=100)
    verdict: VerdictLabel | None = None
    verdict_details: Verdict | None = None
    reason: str = Field(min_length=1, max_length=2_000)


class RunResult(StrictModel):
    """Typed result envelope shared by Discover and Validate runs."""

    outcome: str = Field(pattern="^(completed|insufficient_evidence)$")
    query: str = Field(min_length=1, max_length=10_000)
    candidates: list[CandidateResult] = Field(default_factory=list, max_length=20)
    evidence: list[EvidenceItem] = Field(default_factory=list, max_length=100)
    verdict: Verdict | None = None
    backend: str | None = Field(default=None, max_length=128)
    fallback_used: bool = False
    reason: str | None = Field(default=None, max_length=2_000)


class ClaimReview(StrictModel):
    idea_id: str = Field(min_length=1, max_length=128)
    dimension: DimensionName
    claim: str = Field(min_length=1, max_length=5_000)
    action: Literal["keep", "remove"]
    reason: str = Field(min_length=1, max_length=2_000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=100)


class ObjectionApplication(StrictModel):
    review: ClaimReview
    adjustment: ChallengeAdjustment


class RunStatusResponse(StrictModel):
    run_id: str
    kind: RunKind
    status: RunStatus
    parent_run_id: str | None = None
    applied_change: str | None = None
    owner_id: str | None = None
    events: list[RunEvent] = Field(default_factory=list)
    verdict: Verdict | None = None
    result: RunResult | None = None
    challenge_reviews: list[ClaimReview] = Field(default_factory=list, max_length=200)
    clarification_question: str | None = None
    spent_usd: float = Field(default=0, ge=0)
    pending_cost_usd: float = Field(default=0, ge=0)


class IdeaComparison(StrictModel):
    left: RunStatusResponse
    right: RunStatusResponse

    @model_validator(mode="after")
    def require_distinct_completed_ideas(self) -> Self:
        first, second = self.left.verdict, self.right.verdict
        if first is None or second is None or first.idea_id == second.idea_id:
            raise ValueError("comparison requires two different scored ideas")
        if self.left.status != RunStatus.COMPLETED or self.right.status != RunStatus.COMPLETED:
            raise ValueError("comparison requires completed ideas")
        return self


class TraceRecord(StrictModel):
    run_id: str = Field(min_length=1, max_length=128)
    step_id: int = Field(ge=1)
    parent_step: int | None = Field(default=None, ge=1)
    agent: str = Field(min_length=1, max_length=128)
    kind: TraceKind
    tool: str | None = Field(default=None, max_length=128)
    input: Any
    output: Any
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    retries: int = Field(default=0, ge=0)
    model: str | None = Field(default=None, max_length=128)
    cache_hit: bool = False
    error: str | None = None
    ts: datetime = Field(default_factory=utc_now)
