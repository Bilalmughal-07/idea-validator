from __future__ import annotations

from fastapi.testclient import TestClient

from services.agents.src.api import app


def test_agents_health_boundary() -> None:
    client = TestClient(app)

    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["status"] == "ready"


def test_debate_api_returns_bounded_evidence_turns() -> None:
    client = TestClient(app)
    payload = {
        "idea_id": "idea-1",
        "statement": "Students report a weekly planning problem",
        "evidence_ids": ["e1", "e2", "e3"],
        "evidence": {
            "e1": "Students report a weekly planning problem.",
            "e2": "Students report a weekly planning problem in interviews.",
            "e3": "Students report a weekly planning problem in surveys.",
        },
        "max_rounds": 3,
    }

    response = client.post("/debate", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ACCEPTED"
    assert body["rounds"] <= 3
    assert [turn["role"] for turn in body["turns"]] == ["ideator", "gap_analyst", "skeptic"]
    assert all(turn["evidence_ids"] for turn in body["turns"])
    assert len(body["replay_digest"]) == 24


def test_debate_replay_is_deterministic_and_abstains_without_evidence() -> None:
    client = TestClient(app)
    payload = {
        "idea_id": "idea-2",
        "statement": "Students report a planning problem",
        "evidence_ids": ["e1"],
        "evidence": {"e1": "Students report a planning problem"},
    }

    first = client.post("/debate", json=payload)
    replay = client.post("/debate/replay", json=payload)

    assert first.status_code == 200
    assert replay.status_code == 200
    assert first.json() == replay.json()
    assert first.json()["status"] == "INSUFFICIENT_EVIDENCE"


def test_debate_api_rejects_unbounded_request() -> None:
    client = TestClient(app)

    response = client.post(
        "/debate",
        json={
            "idea_id": "idea-1",
            "statement": "idea",
            "evidence_ids": ["e1"],
            "evidence": {"e1": "evidence"},
            "max_rounds": 4,
        },
    )

    assert response.status_code == 422
