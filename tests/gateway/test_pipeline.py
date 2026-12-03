from datetime import UTC, datetime

from pydantic import HttpUrl, TypeAdapter

from schemas import (
    ComputeAvailability,
    DiscoverRequest,
    EvidenceItem,
    Goal,
    RunKind,
    StudentProfile,
)
from services.gateway.src.pipeline import (
    EmptyEvidenceProvider,
    GatewayPipeline,
    PipelineDependencies,
)
from services.scoring.src.backends import ModelRouter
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
    def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
        assert query
        return evidence()[:top_k]


def pipeline(provider: object) -> GatewayPipeline:
    return GatewayPipeline(
        PipelineDependencies(
            evidence_provider=provider,  # type: ignore[arg-type]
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
