from fastapi.testclient import TestClient

from services.orchestration.src.api import app


def test_orchestration_health_contract() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["service"] == "orchestration"
    assert client.get("/ready").json()["status"] == "ready"
