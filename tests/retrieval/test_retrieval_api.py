from __future__ import annotations

from fastapi.testclient import TestClient

from services.retrieval.src.api import app


def test_retrieval_service_health_boundary() -> None:
    client = TestClient(app)

    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"
