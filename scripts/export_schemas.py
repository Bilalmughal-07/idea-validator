"""Export committed JSON Schema snapshots from the Pydantic contracts."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from schemas import (
    ApprovalRequest,
    ChallengeAdjustment,
    ChallengeRequest,
    ChallengeResponse,
    ClaimReview,
    ClarificationAnswer,
    DimensionScore,
    DiscoverRequest,
    EvidenceItem,
    IdeaCard,
    IdeaComparison,
    LoginRequest,
    ObjectionApplication,
    ProfileUpdateRequest,
    RegisterRequest,
    RunEvent,
    RunStatusResponse,
    StudentProfile,
    TokenResponse,
    TraceRecord,
    UserResponse,
    ValidateRequest,
    Verdict,
    VerdictRequest,
    VerdictThresholds,
    WhatIfApplication,
)
from schemas.version import CONTRACT_VERSION

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "schemas" / "json"
MODELS: dict[str, type[BaseModel]] = {
    "approval-request": ApprovalRequest,
    "challenge-adjustment": ChallengeAdjustment,
    "challenge-request": ChallengeRequest,
    "challenge-response": ChallengeResponse,
    "claim-review": ClaimReview,
    "clarification-answer": ClarificationAnswer,
    "dimension-score": DimensionScore,
    "discover-request": DiscoverRequest,
    "evidence-item": EvidenceItem,
    "idea-card": IdeaCard,
    "idea-comparison": IdeaComparison,
    "login-request": LoginRequest,
    "objection-application": ObjectionApplication,
    "profile-update-request": ProfileUpdateRequest,
    "register-request": RegisterRequest,
    "run-event": RunEvent,
    "run-status-response": RunStatusResponse,
    "student-profile": StudentProfile,
    "token-response": TokenResponse,
    "trace-record": TraceRecord,
    "validate-request": ValidateRequest,
    "verdict": Verdict,
    "user-response": UserResponse,
    "verdict-request": VerdictRequest,
    "verdict-thresholds": VerdictThresholds,
    "what-if-application": WhatIfApplication,
}


def main() -> int:
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, model in MODELS.items():
        schema = model.model_json_schema()
        schema["$comment"] = (
            f"Generated from {model.__name__}; contract version {CONTRACT_VERSION}."
        )
        (TARGET / f"{name}.json").write_text(
            json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print(f"exported {len(MODELS)} schemas to {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
