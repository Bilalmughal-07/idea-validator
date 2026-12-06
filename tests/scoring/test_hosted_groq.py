import json
from io import BytesIO
from unittest.mock import patch

import pytest

from scripts.compare_hosted_groq import api_key, capture


def case():
    return {
        "idea_id": "held-out-1", "idea": "An evidence viewer", "dimension": "feasibility",
        "evidence": "A public source snippet.", "evidence_ids": ["card-1"], "score": 2,
    }


def test_missing_key_fails_before_any_request(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        api_key(tmp_path / "missing.env")


def test_local_env_key_is_loaded_without_printing_it(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    path = tmp_path / ".env"
    path.write_text('GROQ_API_KEY="test-placeholder"\n', encoding="utf-8")
    assert api_key(path) == "test-placeholder"


def test_hosted_prediction_preserves_usage_and_reference_labels():
    envelope = {
        "id": "provider-request-1", "model": "test-model",
        "choices": [{"message": {"content": json.dumps({
            "score": 3, "evidence_ids": ["card-1"],
        })}}], "usage": {"total_tokens": 200},
    }
    with patch("scripts.compare_hosted_groq.urlopen", return_value=BytesIO(
        json.dumps(envelope).encode()
    )) as request:
        result = capture(case(), "test-model", "test-placeholder")
    assert result["json_valid"] is True
    assert result["expected_score"] == 2
    assert result["predicted_score"] == 3
    assert result["usage"] == {"total_tokens": 200}
    assert result["model"] == "hosted"
    assert "test-placeholder" not in json.dumps(result)
    sent = json.loads(request.call_args.args[0].data)
    assert sent["temperature"] == 0
    assert sent["max_tokens"] == 1024


def test_invalid_response_is_recorded_as_invalid():
    envelope = {"choices": [{"message": {"content": "Not JSON"}}]}
    with patch("scripts.compare_hosted_groq.urlopen", return_value=BytesIO(
        json.dumps(envelope).encode()
    )):
        result = capture(case(), "test-model", "test-placeholder")
    assert result["json_valid"] is False
    assert result["predicted_score"] is None
    assert result["raw_output"] == "Not JSON"
