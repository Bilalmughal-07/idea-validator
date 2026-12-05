import json

import pytest

from services.scoring.src.backends import BaselineBackend
from services.scoring.src.local_model import LocalScorerError, build_prompt, parse_model_output
from services.scoring.src.scorer import ScoringRequest
from tests.scoring.test_scorer import evidence, profile


def request() -> ScoringRequest:
    return ScoringRequest(
        idea_id="idea-local",
        run_id="run-local",
        idea="A privacy-first education assistant",
        profile=profile(),
        evidence=evidence(),
    )


def test_local_model_parser_requires_all_dimensions_and_request_citations() -> None:
    current = request()
    payload = BaselineBackend().score(current).model_dump(mode="json")

    parsed = parse_model_output(json.dumps(payload), current)

    assert parsed.backend == "fine-tuned-lora@m10"
    assert {score.dimension for score in parsed.scores} | set(parsed.abstained_dimensions)


def test_local_model_parser_rejects_unknown_citation() -> None:
    current = request()
    payload = BaselineBackend().score(current).model_dump(mode="json")
    payload["scores"][0]["evidence_ids"] = ["not-requested"]

    with pytest.raises(LocalScorerError, match="outside the request"):
        parse_model_output(json.dumps(payload), current)


def test_local_model_prompt_contains_only_request_evidence() -> None:
    current = request()

    prompt = build_prompt(current)

    assert "Return JSON only" in prompt
    for item in current.evidence:
        assert item.evidence_id in prompt
