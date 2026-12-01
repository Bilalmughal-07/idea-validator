from fastapi.testclient import TestClient

from services.scoring.src.api import app


def test_scoring_health_and_ready() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["service"] == "scoring"
    assert client.get("/ready").json()["status"] == "ready"


def test_model_status_distinguishes_baseline_readiness_from_m10_configuration() -> None:
    client = TestClient(app)
    response = client.get("/model-status")

    assert response.status_code == 200
    assert response.json()["primary_configured"] is False
    assert response.json()["mode"] == "baseline_fallback_only"
