"""M12 guardrail health, claim-check, input, and approval boundaries."""

from __future__ import annotations

import os
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from schemas import ChallengeAdjustment, DimensionName

from .rails import (
    ApprovalGate,
    ApprovalResult,
    ClaimCheck,
    ClaimChecker,
    InputRail,
    InputRailResult,
)

app = FastAPI(title="Idea Validator Guardrails", version="m12@v1")
rail = InputRail()
checker = ClaimChecker()


def _configured_budget() -> float:
    try:
        return max(0.0, float(os.getenv("APPROVAL_BUDGET_USD", "1.0")))
    except ValueError:
        return 0.0


approval_gate = ApprovalGate(budget_usd=_configured_budget())


class InputCheckRequest(BaseModel):
    text: str = Field(default="", max_length=10_000)


class ClaimCheckRequest(BaseModel):
    claim: str = Field(min_length=1, max_length=2_000)
    evidence: dict[str, str] = Field(default_factory=dict, max_length=50)
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("claim")
    @classmethod
    def claim_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("claim must not be blank")
        return value


class ApprovalRequest(BaseModel):
    estimated_cost_usd: float = Field(ge=0.0, le=100_000.0)
    approved: bool = False


class ClaimCheckResponse(BaseModel):
    claim: str
    supported: bool
    evidence_ids: tuple[str, ...]
    missing_terms: tuple[str, ...]
    reason: str


class ApprovalResponse(BaseModel):
    approval_required: bool
    allowed: bool
    reason: str


class ChallengeRequest(ClaimCheckRequest):
    dimension: DimensionName


class ChallengeResponse(BaseModel):
    dimension: DimensionName
    accepted: bool
    action: Literal["keep", "remove"]
    evidence_ids: tuple[str, ...]
    missing_terms: tuple[str, ...]
    reason: str
    adjustment: ChallengeAdjustment | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "guardrails", "status": "ok", "version": "m12@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "guardrails", "status": "ready", "version": "m12@v1"}


@app.post("/input/check")
def check_input(payload: InputCheckRequest) -> InputRailResult:
    return rail.validate(payload.text)


@app.post("/check", response_model=ClaimCheckResponse)
def check_claim(payload: ClaimCheckRequest) -> ClaimCheckResponse:
    result = checker.check(
        payload.claim,
        payload.evidence,
        evidence_ids=tuple(payload.evidence_ids),
    )
    return _claim_response(result)


@app.post("/approval", response_model=ApprovalResponse)
def check_approval(payload: ApprovalRequest) -> ApprovalResponse:
    result = approval_gate.evaluate(payload.estimated_cost_usd, approved=payload.approved)
    return _approval_response(result)


@app.post("/challenge", response_model=ChallengeResponse)
def challenge(payload: ChallengeRequest) -> ChallengeResponse:
    result = checker.check(
        payload.claim,
        payload.evidence,
        evidence_ids=tuple(payload.evidence_ids),
    )
    adjustment = (
        ChallengeAdjustment(
            dimension=payload.dimension,
            score_reduction=0.5,
            confidence_reduction=0.1,
        )
        if result.supported
        else None
    )
    return ChallengeResponse(
        dimension=payload.dimension,
        accepted=result.supported,
        action="keep" if result.supported else "remove",
        evidence_ids=result.evidence_ids,
        missing_terms=result.missing_terms,
        reason=result.reason,
        adjustment=adjustment,
    )


def _claim_response(result: ClaimCheck) -> ClaimCheckResponse:
    return ClaimCheckResponse(
        claim=result.claim,
        supported=result.supported,
        evidence_ids=result.evidence_ids,
        missing_terms=result.missing_terms,
        reason=result.reason,
    )


def _approval_response(result: ApprovalResult) -> ApprovalResponse:
    return ApprovalResponse(
        approval_required=result.approval_required,
        allowed=result.allowed,
        reason=result.reason,
    )
