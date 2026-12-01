from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from schemas import ComputeAvailability, Goal, StudentProfile, TokenResponse, UserResponse
from services.gateway.src import main

client = TestClient(main.app)


def payload() -> dict[str, object]:
    return {
        "profile": {
            "user_id": "u_12",
            "skills": ["python", "react"],
            "hours_per_week": 10,
            "weeks_available": 12,
            "team_size": 2,
            "compute": "laptop",
            "goal": "portfolio",
            "interests": ["education"],
        },
    }


def test_health_and_ready_are_available() -> None:
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"


def test_discover_creates_a_run_and_event() -> None:
    response = client.post("/discover", json={**payload(), "niche": "education"})
    assert response.status_code == 202
    run_id = response.json()["run_id"]

    run = client.get(f"/runs/{run_id}")
    assert run.status_code == 200
    assert run.json()["kind"] == "discover"
    assert run.json()["events"][0]["kind"] == "run_started"
    assert run.json()["events"][-1]["kind"] == "run_completed"
    assert any(event["agent"] == "accept_request" for event in run.json()["events"])
    assert run.json()["result"]["outcome"] == "insufficient_evidence"


def test_validate_rejects_an_empty_idea() -> None:
    response = client.post("/validate", json={**payload(), "idea": "  "})
    assert response.status_code == 422


def test_unknown_run_is_not_found() -> None:
    assert client.get("/runs/run_missing").status_code == 404


class FakeProfileClient:
    def __init__(self) -> None:
        self.profile = StudentProfile(
            user_id="u_gateway",
            skills=["python"],
            hours_per_week=10,
            weeks_available=12,
            team_size=1,
            compute=ComputeAvailability.LAPTOP,
            goal=Goal.PORTFOLIO,
        )

    def register(self, request: object) -> TokenResponse:
        del request
        return TokenResponse(
            access_token="token",
            user=UserResponse(
                user_id="u_gateway",
                email="student@example.com",
                created_at=datetime(2026, 12, 1, tzinfo=UTC),
            ),
        )

    def login(self, request: object) -> TokenResponse:
        return self.register(request)

    def get_profile(self, token: str) -> StudentProfile:
        assert token == "token"
        return self.profile

    def update_profile(self, token: str, request: object) -> StudentProfile:
        assert token == "token"
        del request
        return self.profile


def test_gateway_proxies_auth_and_profile_to_configured_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main, "profile_client", FakeProfileClient())
    registered = client.post(
        "/auth/register",
        json={"email": "student@example.com", "password": "correct horse battery staple"},
    )
    assert registered.status_code == 201
    assert registered.json()["user"]["user_id"] == "u_gateway"

    profile = client.get("/profile", headers={"authorization": "Bearer token"})
    assert profile.status_code == 200
    assert profile.json()["user_id"] == "u_gateway"


def test_profile_requires_bearer_token() -> None:
    assert client.get("/profile").status_code == 401
