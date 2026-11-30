from __future__ import annotations

from fastapi.testclient import TestClient

from services.collection.src.api import app


def test_collection_health_and_allow_list_boundary() -> None:
    client = TestClient(app)

    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"
    allowed = client.get("/policy/check", params={"url": "https://api.github.com/search"})
    denied = client.get("/policy/check", params={"url": "https://example.com"})

    assert allowed.status_code == 200
    assert allowed.json()["host"] == "api.github.com"
    assert denied.status_code == 403
