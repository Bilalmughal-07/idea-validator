"""Export committed JSON Schema snapshots from the Pydantic contracts."""

from __future__ import annotations

import json
from pathlib import Path

from schemas import (
    ApprovalRequest,
    ChallengeAdjustment,
    DimensionScore,
    DiscoverRequest,
    EvidenceItem,
    IdeaCard,
    RunEvent,
    RunStatusResponse,
    StudentProfile,
    TraceRecord,
    ValidateRequest,
    Verdict,
    VerdictRequest,
    VerdictThresholds,
)
from schemas.version import CONTRACT_VERSION

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "schemas" / "json"
MODELS = {
    "approval-request": ApprovalRequest,
    "challenge-adjustment": ChallengeAdjustment,
    "dimension-score": DimensionScore,
    "discover-request": DiscoverRequest,
    "evidence-item": EvidenceItem,
    "idea-card": IdeaCard,
    "run-event": RunEvent,
    "run-status-response": RunStatusResponse,
    "student-profile": StudentProfile,
    "trace-record": TraceRecord,
    "validate-request": ValidateRequest,
    "verdict": Verdict,
    "verdict-request": VerdictRequest,
    "verdict-thresholds": VerdictThresholds,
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
