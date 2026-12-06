from __future__ import annotations

import json
from typing import Any
from urllib.request import Request

import pytest

from services.scoring.src import backends
from services.scoring.src.backends import (
    BaselineBackend,
    ModelRouter,
    RemoteScorerBackend,
    RemoteScorerError,
)
from services.scoring.src.scorer import ScoringRequest, ScoringResponse
from tests.scoring.test_scorer import evidence, profile


class BrokenBackend:
    name = "fine-tuned@unavailable"

    def score(self, request: ScoringRequest) -> ScoringResponse:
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
    assert result.response.fallback_reason == "model server timed out"


class FakeHTTPResponse:
    def __init__(self, body: dict[str, Any]) -> None:
        self._body = json.dumps(body).encode("utf-8")

    def __enter__(self) -> FakeHTTPResponse:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


def test_remote_backend_requires_a_contract_valid_complete_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = BaselineBackend().score(request())
    sent: dict[str, object] = {}

    def fake_urlopen(outbound: Request, *, timeout: float) -> FakeHTTPResponse:
        sent["url"] = outbound.full_url
        sent["timeout"] = timeout
        return FakeHTTPResponse(expected.model_dump(mode="json"))

    monkeypatch.setattr(backends, "urlopen", fake_urlopen)

    result = RemoteScorerBackend("https://scorer.example", timeout_seconds=2).score(request())

    assert result.scores == expected.scores
    assert sent == {"url": "https://scorer.example/score", "timeout": 2}


def test_remote_backend_rejects_incomplete_dimension_coverage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    malformed = BaselineBackend().score(request()).model_dump(mode="json")
    malformed["scores"] = malformed["scores"][:5]

    monkeypatch.setattr(backends, "urlopen", lambda *_args, **_kwargs: FakeHTTPResponse(malformed))

    with pytest.raises(RemoteScorerError, match="all six dimensions"):
        RemoteScorerBackend("https://scorer.example").score(request())


def test_invalid_remote_configuration_is_explicit_baseline_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("M10_SCORER_URL", "file:///not-a-service")

    router = ModelRouter.from_environment()
    result = router.score(request())

    assert result.fallback_used is True
    assert result.fallback_reason == "M10_SCORER_URL must use http or https"
    assert router.model_status()["primary_configured"] is False


@pytest.mark.parametrize("invalid_response", ["unknown_citation", "duplicate_dimension"])
def test_remote_response_uses_only_request_citations_and_unique_dimensions(
    monkeypatch: pytest.MonkeyPatch, invalid_response: str,
) -> None:
    original = BaselineBackend().score(request()).model_dump(mode="json")
    scores = original["scores"]
    if invalid_response == "unknown_citation":
        scores[0]["evidence_ids"] = ["not_in_the_request"]
        expected_reason = "cited evidence outside the request"
    else:
        original["abstained_dimensions"] = [scores[-1]["dimension"]]
        scores[-1] = scores[0].copy()
        expected_reason = "repeated a dimension"
    monkeypatch.setattr(backends, "urlopen", lambda *_a, **_kw: FakeHTTPResponse(original))

    result = ModelRouter(primary=RemoteScorerBackend("https://scorer.example")).score(request())

    assert result.fallback_used is True
    assert result.fallback_reason and expected_reason in result.fallback_reason
    assert result.response.scores == BaselineBackend().score(request()).scores
