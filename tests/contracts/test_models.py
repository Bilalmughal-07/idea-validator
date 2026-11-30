from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from schemas import (
    ComputeAvailability,
    DimensionName,
    DimensionScore,
    EvidenceItem,
    Goal,
    IdeaCard,
    StudentProfile,
    VerdictWeights,
)


def profile() -> StudentProfile:
    return StudentProfile(
        user_id="u_12",
        skills=["python", "react"],
        hours_per_week=10,
        weeks_available=12,
        team_size=2,
        compute=ComputeAvailability.LAPTOP,
        goal=Goal.PORTFOLIO,
        interests=["education"],
    )


def test_student_profile_matches_guide_shape() -> None:
    assert profile().model_dump()["hours_per_week"] == 10


def test_score_rejects_missing_evidence() -> None:
    with pytest.raises(ValidationError):
        DimensionScore(
            dimension=DimensionName.DEMAND_PAIN,
            score=3.5,
            confidence=0.7,
            evidence_ids=[],
            reason="reason",
            rubric_version="demand_pain@v3",
            model="scorer-lora@v2",
        )


def test_weights_must_sum_to_one_hundred() -> None:
    with pytest.raises(ValidationError):
        VerdictWeights(
            demand_pain=10,
            competition=10,
            differentiation=10,
            feasibility=10,
            risk=10,
            learning=10,
        )


def test_card_preserves_provenance_and_dates() -> None:
    now = datetime.now(UTC)
    card = IdeaCard(
        id="card_8f21",
        name="ExampleApp",
        summary="One line on what it does",
        problem="Export is slow",
        customer="Developers",
        niche_tags=["devtools"],
        source="hackernews",
        url="https://example.com/app",
        fetched_at=now,
        text="Cleaned text used for embeddings",
    )
    assert str(card.url) == "https://example.com/app"
    assert card.fetched_at == now


def test_evidence_requires_a_public_url() -> None:
    with pytest.raises(ValidationError):
        EvidenceItem(
            evidence_id="card_8f21#c2",
            card_id="card_8f21",
            quote="Export is slow",
            source="hackernews",
            url="not-a-url",
            retrieved_at=datetime.now(UTC),
        )
