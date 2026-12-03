from concurrent.futures import ThreadPoolExecutor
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


def test_validate_pauses_a_vague_idea_and_uses_the_answer_in_retrieval() -> None:
    response = client.post("/validate", json={**payload(), "idea": "A useful app"})
    assert response.status_code == 202
    assert response.json()["status"] == "waiting_for_answer"
    path = f"/runs/{response.json()['run_id']}"
    waiting = client.get(path).json()
    assert waiting["clarification_question"]
    assert waiting["result"] is None
    assert client.get(path + "/trace").json() == []
    assert client.post(path + "/approve", json={"decision": "approve"}).status_code == 409

    answer = {"audience": "part-time students", "problem": "plan study around work shifts"}
    response = client.post(path + "/answer", json=answer)

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "completed"
    assert result["clarification_question"] is None
    assert "part-time students" in result["result"]["query"]
    assert "plan study around work shifts" in result["result"]["query"]
    assert client.post(path + "/answer", json=answer).status_code == 409


def test_validate_skips_clarification_for_a_specific_idea() -> None:
    response = client.post(
        "/validate",
        json={**payload(), "idea": "Help part-time students plan study around work shifts"},
    )

    assert response.status_code == 202
    assert response.json()["status"] == "completed"
    result = client.get(f"/runs/{response.json()['run_id']}").json()
    assert result["clarification_question"] is None
    assert all(e["kind"] != "clarification_required" for e in result["events"])


def test_answering_a_vague_deep_search_still_requires_cost_approval() -> None:
    started = client.post("/validate", json={**payload(), "idea": "An app", "deep_search": True})
    path = f"/runs/{started.json()['run_id']}"
    response = client.post(
        path + "/answer", json={"audience": "students", "problem": "find study groups"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "waiting_for_approval"
    assert response.json()["pending_cost_usd"] == 0.05
    assert client.get(path + "/trace").json() == []


def test_unknown_run_is_not_found() -> None:
    assert client.get("/runs/run_missing").status_code == 404


def test_live_run_stream_reconnects_after_last_received_event() -> None:
    started = client.post("/discover", json={**payload(), "live_events": True})
    assert started.json()["status"] == "queued"
    path = f"/runs/{started.json()['run_id']}"
    completed = client.get(path).json()
    assert completed["status"] == "completed"
    assert any(event["tool"] == "search_kb" for event in completed["events"])

    stream = client.get(
        path + "/events?follow=1",
        headers={"accept": "text/event-stream", "last-event-id": "2"},
    )

    assert stream.status_code == 200
    ids = [int(line[4:]) for line in stream.text.splitlines() if line.startswith("id: ")]
    assert ids == [event["sequence"] for event in completed["events"] if event["sequence"] > 2]
    assert 'event: run_state\ndata: {"status":"completed"' in stream.text
    assert "event: end" in stream.text


def test_deep_search_waits_for_approval_and_records_a_trace() -> None:
    response = client.post(
        "/discover", json={**payload(), "niche": "education", "deep_search": True}
    )
    assert response.status_code == 202
    assert response.json()["status"] == "waiting_for_approval"
    run_id = response.json()["run_id"]

    waiting = client.get(f"/runs/{run_id}").json()
    assert waiting["pending_cost_usd"] == 0.05
    assert waiting["result"] is None

    approved = client.post(f"/runs/{run_id}/approve", json={"decision": "approve"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "completed"
    assert approved.json()["result"]["outcome"] == "insufficient_evidence"

    trace = client.get(f"/runs/{run_id}/trace")
    assert trace.status_code == 200
    assert [record["agent"] for record in trace.json()] == ["retrieval", "orchestrator"]

    stream = client.get(f"/runs/{run_id}/events", headers={"accept": "text/event-stream"})
    assert stream.status_code == 200
    assert "event: run_event" in stream.text
    assert "event: end" in stream.text


def test_declining_deep_search_cancels_without_running_the_pipeline() -> None:
    started = client.post(
        "/discover", json={**payload(), "niche": "education", "deep_search": True}
    )
    run_id = started.json()["run_id"]

    declined = client.post(f"/runs/{run_id}/approve", json={"decision": "decline"})

    assert declined.status_code == 200
    assert declined.json()["status"] == "cancelled"
    assert declined.json()["result"] is None
    assert declined.json()["pending_cost_usd"] == 0
    assert declined.json()["spent_usd"] == 0
    assert declined.json()["events"][-1]["kind"] == "run_cancelled"


@pytest.mark.parametrize("initial_decision", ["approve", "decline"])
def test_approval_decision_cannot_change_a_finished_run(initial_decision: str) -> None:
    started = client.post("/discover", json={**payload(), "deep_search": True})
    run_path = f"/runs/{started.json()['run_id']}"
    first = client.post(f"{run_path}/approve", json={"decision": initial_decision})
    repeat = client.post(f"{run_path}/approve", json={"decision": "decline"})

    assert first.status_code == 200
    assert repeat.status_code == 409
    assert client.get(run_path).json() == first.json()


def test_concurrent_approval_and_decline_accept_only_one_decision() -> None:
    started = client.post("/discover", json={**payload(), "deep_search": True})
    run_path = f"/runs/{started.json()['run_id']}"
    with ThreadPoolExecutor(max_workers=2) as executor:
        approve = executor.submit(client.post, f"{run_path}/approve", json={"decision": "approve"})
        decline = executor.submit(client.post, f"{run_path}/approve", json={"decision": "decline"})
        accepted, rejected = sorted(
            (approve.result(), decline.result()), key=lambda response: response.status_code
        )

    assert accepted.status_code == 200
    assert rejected.status_code == 409
    assert client.get(run_path).json() == accepted.json()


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
