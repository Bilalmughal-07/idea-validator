from fastapi.testclient import TestClient

from services.gateway.src.main import app

client = TestClient(app)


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
