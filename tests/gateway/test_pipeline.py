from datetime import UTC, datetime

import pytest
from pydantic import HttpUrl, TypeAdapter

from schemas import (
    ComputeAvailability,
    DimensionName,
    DimensionScore,
    DiscoverRequest,
    EvidenceItem,
    GateResult,
    Goal,
    RunKind,
    StudentProfile,
    VerdictLabel,
)
from services.gateway.src.pipeline import (
    EmptyEvidenceProvider,
    EvidenceProvider,
    GatewayPipeline,
    PipelineDependencies,
)
from services.scoring.src.backends import ModelRouter
from services.scoring.src.scorer import ScoringRequest, ScoringResponse
from services.verdict.src.engine import VerdictEngine

HTTP_URL = TypeAdapter(HttpUrl)


def profile() -> StudentProfile:
    return StudentProfile(
        user_id="u_pipeline",
        skills=["python", "research"],
        hours_per_week=10,
        weeks_available=12,
        team_size=1,
        compute=ComputeAvailability.LAPTOP,
        goal=Goal.PORTFOLIO,
        interests=["education"],
    )


def evidence() -> list[EvidenceItem]:
    return [
        EvidenceItem(
            evidence_id="ev_hn_1",
            card_id="card_1",
            quote=(
                "Customers report a painful problem and need a unique prototype; existing "
                "competitors are crowded, but privacy risk is understood."
            ),
            source="hacker-news",
            url=HTTP_URL.validate_python("https://example.com/hn-1"),
            retrieved_at=datetime(2026, 12, 1, tzinfo=UTC),
        ),
        EvidenceItem(
            evidence_id="ev_git_1",
            card_id="card_2",
            quote="Developers need a faster way to build and learn with a safer alternative.",
            source="github",
            url=HTTP_URL.validate_python("https://example.com/git-1"),
            retrieved_at=datetime(2026, 12, 1, tzinfo=UTC),
        ),
        EvidenceItem(
            evidence_id="ev_dev_1",
            card_id="card_3",
            quote="The customer demand and market gap justify a focused build.",
            source="devto",
            url=HTTP_URL.validate_python("https://example.com/dev-1"),
            retrieved_at=datetime(2026, 12, 1, tzinfo=UTC),
        ),
    ]


class StaticProvider:
    def __init__(self, items: list[EvidenceItem] | None = None) -> None:
        self.items = items if items is not None else evidence()

    def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
        assert query
        return self.items[:top_k]


def pipeline(provider: EvidenceProvider) -> GatewayPipeline:
    return GatewayPipeline(
        PipelineDependencies(
            evidence_provider=provider,
            scorer=ModelRouter(),
            verdict_engine=VerdictEngine(),
        )
    )


def request() -> DiscoverRequest:
    return DiscoverRequest(profile=profile(), niche="education")


def test_unconfigured_retrieval_returns_explicit_insufficient_evidence() -> None:
    result = pipeline(EmptyEvidenceProvider()).execute(
        RunKind.DISCOVER, request(), run_id="run_empty"
    )

    assert result.outcome == "insufficient_evidence"
    assert result.candidates == []
    assert result.verdict is None
    assert result.reason is not None


def test_evidence_pipeline_scores_and_verdicts_cited_candidates() -> None:
    result = pipeline(StaticProvider()).execute(
        RunKind.DISCOVER, request(), run_id="run_evidence"
    )

    assert result.outcome == "completed"
    assert result.verdict is not None
    assert len(result.verdict.scores) == 6
    assert result.backend == "deterministic-baseline@m9"
    assert result.fallback_used is True
    assert result.candidates[0].evidence_ids == ["ev_hn_1", "ev_git_1", "ev_dev_1"]


class DiscoveryTestScorer:
    name = "test-discovery-scorer"

    def __init__(self, cases: tuple[tuple[float, float], ...]) -> None:
        self.cases = cases

    def score(self, request: ScoringRequest) -> ScoringResponse:
        value, confidence = self.cases[int(request.idea_id[-1]) - 1]
        return ScoringResponse(
            idea_id=request.idea_id,
            run_id=request.run_id,
            scores=[
                DimensionScore(
                    dimension=dimension, score=value, confidence=confidence,
                    evidence_ids=[item.evidence_id for item in request.evidence],
                    reason="Cited assessment for ranking regression",
                    rubric_version="test", model=self.name,
                )
                for dimension in DimensionName
            ],
            rubric_versions={},
        )


@pytest.mark.parametrize(
    "cases",
    [
        ((2.0, 0.9), (4.5, 0.9), (4.5, 0.9)),
        ((5.0, 0.2), (4.5, 0.9), (4.5, 0.8)),
    ],
)
def test_discover_ranks_m11_results_and_keeps_ties_in_input_order(
    cases: tuple[tuple[float, float], ...],
) -> None:
    service = GatewayPipeline(
        PipelineDependencies(
            evidence_provider=StaticProvider(),
            scorer=ModelRouter(primary=DiscoveryTestScorer(cases)),
            verdict_engine=VerdictEngine(),
        )
    )

    result = service.execute(RunKind.DISCOVER, request(), run_id="rank")

    assert [idea.idea_id for idea in result.candidates] == [
        "idea_rank_2", "idea_rank_3", "idea_rank_1",
    ]
    assert [idea.rank for idea in result.candidates] == [1, 2, 3]
    assert result.verdict is not None and result.verdict.idea_id == result.candidates[0].idea_id
    assert len({idea.title for idea in result.candidates}) == 3
    for idea in result.candidates:
        assert idea.verdict_details is not None and idea.verdict_details.idea_id == idea.idea_id
        assert len(idea.verdict_details.scores) == 6


@pytest.mark.parametrize(
    ("goal", "weights"),
    [
        (Goal.STARTUP, (25, 20, 20, 15, 15, 5)),
        (Goal.PORTFOLIO, (15, 15, 15, 25, 10, 20)),
        (Goal.COURSE_PROJECT, (10, 10, 15, 35, 10, 20)),
    ],
)
def test_discover_uses_the_students_goal_weights(goal: Goal, weights: tuple[int, ...]) -> None:
    student = profile().model_copy(update={"goal": goal})
    payload = DiscoverRequest(profile=student, niche="education")
    result = pipeline(StaticProvider()).execute(RunKind.DISCOVER, payload, run_id="run_goal")

    assert result.verdict is not None
    applied = result.verdict.weights
    assert (
        applied.demand_pain, applied.competition, applied.differentiation,
        applied.feasibility, applied.risk, applied.learning,
    ) == weights


def test_three_distinct_documents_on_two_platforms_pass_the_evidence_gate() -> None:
    first, second, third = evidence()
    provider = StaticProvider([first, second, third.model_copy(update={"source": second.source})])

    result = pipeline(provider).execute(RunKind.DISCOVER, request(), run_id="run_coverage")

    assert result.verdict is not None
    assert result.verdict.gates.evidence == GateResult.PASS
    coverage = result.verdict.gate_explanations["evidence"]
    assert coverage == "3 independent sources across 2 platforms"


def test_same_document_fragments_do_not_satisfy_minimum_sources() -> None:
    first, second, third = evidence()
    url_with_fragment = HTTP_URL.validate_python(f"{second.url}#additional-chunk")
    same_document = third.model_copy(update={"url": url_with_fragment, "source": second.source})
    provider = StaticProvider([first, second, same_document])

    result = pipeline(provider).execute(RunKind.DISCOVER, request(), run_id="run_duplicates")

    assert result.verdict is not None
    assert result.verdict.verdict == VerdictLabel.INSUFFICIENT_EVIDENCE
    assert result.reason is not None
    assert "at least 3" in result.reason
    assert "2 independent sources across 2 platforms" in result.reason
