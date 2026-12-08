import pytest
from fastapi.testclient import TestClient

from services.gateway.src import main
from services.gateway.src.rate_limit import WriteRateLimit


def test_ui_shell_is_served_by_the_gateway() -> None:
    client = TestClient(main.app)
    homepage = client.get("/", follow_redirects=False)
    assert homepage.status_code == 307
    assert homepage.headers["location"] == "/ui/"
    response = client.get("/ui/")
    assert response.status_code == 200
    assert "Idea Validator" in response.text
    assert "Create account" in response.text
    assert "Save profile" in response.text
    script = client.get("/ui/app.js")
    assert script.status_code == 200
    assert "/auth/" in script.text


def test_runtime_configuration_uses_only_same_origin_prefixes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = TestClient(main.app)
    monkeypatch.setenv("PUBLIC_API_PREFIX", "/api/")
    response = client.get("/ui/runtime-config.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert '"apiPrefix": "/api"' in response.text
    monkeypatch.setenv("PUBLIC_API_PREFIX", "//elsewhere.example")
    assert '"apiPrefix": ""' in client.get("/ui/runtime-config.js").text


def test_gateway_rate_limit_rejects_writes_and_resets_without_affecting_health(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    current_time = [120.0]
    monkeypatch.setattr(main, "write_rate_limit", WriteRateLimit(
        auth_limit=2, window_seconds=10, clock=lambda: current_time[0],
    ))
    client = TestClient(main.app)
    for _ in range(2):
        assert client.post("/auth/login", json={}).status_code == 422
    limited = client.post("/auth/login", json={}, headers={"X-Forwarded-For": "192.0.2.7"})
    assert limited.status_code == 429 and limited.headers["retry-after"] == "10"
    assert client.get("/health").status_code == 200
    current_time[0] += 10
    assert client.post("/auth/login", json={}).status_code == 422
