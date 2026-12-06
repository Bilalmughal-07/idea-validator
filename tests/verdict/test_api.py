from fastapi.testclient import TestClient

from services.verdict.src.api import app
from tests.verdict.test_engine import make_request

client = TestClient(app)


def test_verdict_endpoint_returns_deterministic_engine_result() -> None:
    response = client.post("/verdict", json=make_request().model_dump(mode="json"))
    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "GO"
    assert body["score"] == 70.5
    assert body["gates"]["evidence"] == "pass"
