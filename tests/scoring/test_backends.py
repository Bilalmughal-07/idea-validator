from services.scoring.src.backends import BaselineBackend, ModelRouter
from services.scoring.src.scorer import ScoringRequest
from tests.scoring.test_scorer import evidence, profile


class BrokenBackend:
    name = "fine-tuned@unavailable"

    def score(self, request: ScoringRequest):
        raise TimeoutError("model server timed out")


def request() -> ScoringRequest:
    return ScoringRequest(
        idea_id="idea_router",
        run_id="run_router",
        idea="A privacy-first education assistant",
        profile=profile(),
        evidence=evidence(),
    )


def test_missing_primary_uses_explicit_baseline_fallback() -> None:
    result = ModelRouter().score(request())

    assert result.backend == BaselineBackend.name
    assert result.fallback_used is True
    assert result.response.backend == BaselineBackend.name


def test_primary_failure_falls_back_without_silently_returning_empty_scores() -> None:
    result = ModelRouter(primary=BrokenBackend()).score(request())

    assert result.fallback_used is True
    assert result.fallback_reason == "model server timed out"
    assert len(result.response.scores) == 6
