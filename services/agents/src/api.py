"""M8 agent-behavior health, debate, and replay boundaries."""

from __future__ import annotations

import hashlib
import json

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from .debate import CandidateIdea, DebateTurn, EvidenceDebate

app = FastAPI(title="Idea Validator Agent Behaviors", version="m8@v1")
debate_engine = EvidenceDebate(max_rounds=3)


class DebateRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=128)
    statement: str = Field(min_length=1, max_length=2_000)
    evidence_ids: list[str] = Field(min_length=1, max_length=20)
    evidence: dict[str, str] = Field(min_length=1, max_length=50)
    max_rounds: int = Field(default=3, ge=1, le=3)

    @field_validator("idea_id", "statement")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be blank")
        return value


class DebateTurnResponse(BaseModel):
    role: str
    message: str
    evidence_ids: tuple[str, ...]
    accepted: bool


class DebateResponse(BaseModel):
    status: str
    rounds: int
    turns: tuple[DebateTurnResponse, ...]
    reason: str
    replay_digest: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "agents", "status": "ok", "version": "m8@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "agents", "status": "ready", "version": "m8@v1"}


@app.post("/debate", response_model=DebateResponse)
def debate(payload: DebateRequest) -> DebateResponse:
    return _run_debate(payload)


@app.post("/debate/replay", response_model=DebateResponse)
def replay_debate(payload: DebateRequest) -> DebateResponse:
    """Replay the deterministic debate with the same canonical request contract."""

    return _run_debate(payload)


def _run_debate(payload: DebateRequest) -> DebateResponse:
    candidate = CandidateIdea(
        idea_id=payload.idea_id,
        statement=payload.statement,
        evidence_ids=tuple(dict.fromkeys(payload.evidence_ids)),
    )
    result = EvidenceDebate(max_rounds=payload.max_rounds).run(candidate, payload.evidence)
    return DebateResponse(
        status=result.status,
        rounds=result.rounds,
        turns=tuple(_turn_response(turn) for turn in result.turns),
        reason=result.reason,
        replay_digest=_replay_digest(payload),
    )


def _turn_response(turn: DebateTurn) -> DebateTurnResponse:
    return DebateTurnResponse(
        role=turn.role,
        message=turn.message,
        evidence_ids=turn.evidence_ids,
        accepted=turn.accepted,
    )


def _replay_digest(payload: DebateRequest) -> str:
    canonical = {
        "idea_id": payload.idea_id,
        "statement": payload.statement,
        "evidence_ids": sorted(set(payload.evidence_ids)),
        "evidence": dict(sorted(payload.evidence.items())),
        "max_rounds": payload.max_rounds,
    }
    return hashlib.sha256(
        json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:24]
