from fastapi.testclient import TestClient

from services.scoring.src.api import app


def test_scoring_health_and_ready() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["service"] == "scoring"
    assert client.get("/ready").json()["status"] == "ready"
