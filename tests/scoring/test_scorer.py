from datetime import UTC, datetime

from schemas import ComputeAvailability, DimensionName, EvidenceItem, Goal, StudentProfile
from services.scoring.src.scorer import ParallelScoringService, ScoringRequest


def profile() -> StudentProfile:
    return StudentProfile(
        user_id="u_1",
        skills=["python"],
        hours_per_week=10,
        weeks_available=12,
        team_size=1,
        compute=ComputeAvailability.LAPTOP,
        goal=Goal.PORTFOLIO,
    )


def evidence() -> list[EvidenceItem]:
    return [
        EvidenceItem(
            evidence_id="ev_1",
            card_id="card_1",
            quote=(
                "Customers report a painful problem and need a unique prototype. "
                "Existing competitors are crowded, but the privacy risk is understood."
            ),
            source="fixture",
            url="https://example.com/1",
            retrieved_at=datetime(2026, 12, 1, tzinfo=UTC),
        )
    ]


def test_four_parallel_rubrics_cover_six_dimensions_with_citations() -> None:
    request = ScoringRequest(
        idea_id="idea_1",
        run_id="run_1",
        idea="A privacy-first education assistant",
        profile=profile(),
        evidence=evidence(),
    )

    response = ParallelScoringService().score(request)

    assert len(response.scores) == 6
    assert response.abstained_dimensions == []
    assert {score.dimension for score in response.scores} == set(DimensionName)
    assert len(response.rubric_versions) == 4
    assert all(score.evidence_ids == ["ev_1"] for score in response.scores)
    assert all(score.model == "deterministic-baseline@m9" for score in response.scores)


def test_missing_evidence_abstains_instead_of_inventing_scores() -> None:
    request = ScoringRequest(
        idea_id="idea_2",
        run_id="run_2",
        idea="An idea without supporting evidence",
        profile=profile(),
    )

    response = ParallelScoringService().score(request)

    assert response.scores == []
    assert len(response.abstained_dimensions) == 6
    assert response.abstention_reason is not None
