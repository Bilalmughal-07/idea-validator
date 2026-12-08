import pytest

from schemas import (
    ChallengeAdjustment,
    ComputeAvailability,
    DimensionName,
    DimensionScore,
    Goal,
    StudentProfile,
    VerdictLabel,
    VerdictRequest,
    VerdictThresholds,
    VerdictWeights,
)
from services.verdict.src.engine import VerdictEngine


def make_profile(
    *, hours_per_week: int = 10, weeks_available: int = 12, team_size: int = 2
) -> StudentProfile:
    return StudentProfile(
        user_id="u_12",
        skills=["python", "react"],
        hours_per_week=hours_per_week,
        weeks_available=weeks_available,
        team_size=team_size,
        compute=ComputeAvailability.LAPTOP,
        goal=Goal.PORTFOLIO,
        interests=["education"],
    )


def make_scores(
    *,
    confidence: float = 0.8,
    differentiation: float = 3.0,
    demand: float = 3.5,
    competition: float = 2.0,
    feasibility: float = 4.0,
    risk: float = 3.5,
    learning: float = 4.5,
) -> list[DimensionScore]:
    values = {
        DimensionName.DEMAND_PAIN: demand,
        DimensionName.COMPETITION: competition,
        DimensionName.DIFFERENTIATION: differentiation,
        DimensionName.FEASIBILITY: feasibility,
        DimensionName.RISK: risk,
        DimensionName.LEARNING: learning,
    }
    return [
        DimensionScore(
            dimension=dimension,
            score=score,
            confidence=confidence,
            evidence_ids=[f"card_{index}#c0"],
            features={"n_sources": 4},
            reason="Evidence-backed test score",
            rubric_version="test@v1",
            model="test-model",
        )
        for index, (dimension, score) in enumerate(values.items(), start=1)
    ]


def make_request(**updates: object) -> VerdictRequest:
    values: dict[str, object] = {
        "idea_id": "idea_5",
        "version": 1,
        "run_id": "run_90",
        "profile": make_profile(),
        "scores": make_scores(),
        "weights": VerdictWeights(
            demand_pain=15,
            competition=15,
            differentiation=15,
            feasibility=25,
            risk=10,
            learning=20,
        ),
        "thresholds": VerdictThresholds(t_go=70, t_no=50, floor=1.5),
        "evidence_sources": 4,
        "evidence_platforms": 2,
        "estimated_build_hours": 100,
    }
    values.update(updates)
    return VerdictRequest(**values)


def test_worked_example_has_70_5_score_and_go_verdict() -> None:
    result = VerdictEngine().evaluate(make_request())
    assert result.score == pytest.approx(70.5)
    assert result.verdict == VerdictLabel.GO
    assert result.sensitivity.runs == 14
    assert result.stability == "BORDERLINE"


def test_evidence_gate_abstains_before_score() -> None:
    result = VerdictEngine().evaluate(make_request(evidence_sources=2, evidence_platforms=2))
    assert result.verdict == VerdictLabel.INSUFFICIENT_EVIDENCE
    assert result.gates.evidence.value == "fail"
    assert result.sensitivity.runs == 0


def test_gate_policy_applies_configured_evidence_and_duplicate_cutoffs() -> None:
    thresholds = VerdictThresholds(
        min_evidence_sources=4, min_evidence_platforms=3, duplicate_min_differentiation=4,
    )
    thin = VerdictEngine().evaluate(make_request(thresholds=thresholds))
    assert thin.verdict == VerdictLabel.INSUFFICIENT_EVIDENCE
    assert "4 independent sources across at least 3 platforms" in thin.what_would_make_go[0].change
    duplicate = VerdictEngine().evaluate(make_request(
        thresholds=thresholds, evidence_platforms=3, same_user_duplicate=True,
    ))
    assert duplicate.gates.duplicate.value == "fail"
    assert duplicate.what_would_make_go[0].change.endswith("reaches 4.")


def test_feasibility_gate_returns_no_go() -> None:
    result = VerdictEngine().evaluate(make_request(estimated_build_hours=241))
    assert result.verdict == VerdictLabel.NO_GO
    assert result.gates.feasibility.value == "fail"
    assert "available 240" in result.gate_explanations["feasibility"]


def test_risk_and_duplicate_gates_return_no_go() -> None:
    risk_result = VerdictEngine().evaluate(
        make_request(risk_blocker="requires unlawful data access")
    )
    duplicate_result = VerdictEngine().evaluate(
        make_request(same_user_duplicate=True, scores=make_scores(differentiation=2.5))
    )
    assert risk_result.verdict == VerdictLabel.NO_GO
    assert "unlawful" in risk_result.gate_explanations["risk"]
    assert duplicate_result.verdict == VerdictLabel.NO_GO
    assert duplicate_result.gates.duplicate.value == "fail"


@pytest.mark.parametrize(
    ("differentiation", "base_verdict", "flip"),
    [(3.0, VerdictLabel.GO, "-1"), (2.5, VerdictLabel.NO_GO, "+1")],
)
def test_sensitivity_recomputes_duplicate_gate_at_the_threshold(
    differentiation: float, base_verdict: VerdictLabel, flip: str
) -> None:
    scores = make_scores(
        differentiation=differentiation, demand=5, competition=5, feasibility=5, risk=5, learning=5
    )
    for score in scores:
        if score.dimension == DimensionName.DIFFERENTIATION:
            score.confidence = 0.6

    request = make_request(scores=scores, same_user_duplicate=True)
    verdict = VerdictEngine().evaluate(request)

    assert verdict.verdict == base_verdict
    assert verdict.stability == "BORDERLINE"
    assert verdict.sensitivity.runs == 14
    assert verdict.sensitivity.flips == [f"score:differentiation:{flip}"]

    without_duplicate = VerdictEngine().evaluate(
        request.model_copy(update={"same_user_duplicate": False})
    )
    assert without_duplicate.verdict == VerdictLabel.GO
    assert without_duplicate.stability == "STABLE"


def test_confidence_below_half_abstains() -> None:
    result = VerdictEngine().evaluate(make_request(scores=make_scores(confidence=0.2)))
    assert result.verdict == VerdictLabel.INSUFFICIENT_EVIDENCE
    assert result.confidence < 0.5


def test_floor_breach_produces_pivot_when_score_is_high() -> None:
    result = VerdictEngine().evaluate(make_request(scores=make_scores(demand=1.0)))
    assert result.verdict == VerdictLabel.PIVOT
    assert result.weakest_dimension == DimensionName.DEMAND_PAIN


def test_challenge_score_reduction_is_capped_at_one() -> None:
    result = VerdictEngine().evaluate(
        make_request(
            accepted_challenges=[
                ChallengeAdjustment(
                    dimension=DimensionName.COMPETITION,
                    score_reduction=0.5,
                    confidence_reduction=0.1,
                ),
                ChallengeAdjustment(
                    dimension=DimensionName.COMPETITION,
                    score_reduction=0.5,
                    confidence_reduction=0.1,
                ),
                ChallengeAdjustment(
                    dimension=DimensionName.COMPETITION,
                    score_reduction=0.5,
                    confidence_reduction=0.1,
                ),
            ]
        )
    )
    competition = next(
        score for score in result.scores if score.dimension == DimensionName.COMPETITION
    )
    assert competition.score == pytest.approx(1.0)
    assert competition.confidence == pytest.approx(0.5)


def test_low_score_is_no_go_and_what_if_is_concrete() -> None:
    result = VerdictEngine().evaluate(make_request(scores=make_scores(competition=1.0)))
    assert result.verdict == VerdictLabel.PIVOT
    assert result.what_would_make_go
    assert result.what_would_make_go[0].new_verdict == VerdictLabel.GO
