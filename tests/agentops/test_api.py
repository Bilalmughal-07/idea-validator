from fastapi.testclient import TestClient

from services.agentops.src.api import app


def test_agentops_trace_read_and_metrics() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["service"] == "agentops"
    payload = {
        "run_id": "run_api",
        "step_id": 1,
        "agent": "test",
        "kind": "decision",
        "input": {"x": 1},
        "output": {"ok": True},
    }
    response = client.post("/trace", json=payload)
    assert response.status_code == 200
    assert client.get("/runs/run_api/trace").json()[0]["run_id"] == "run_api"
    assert client.get("/runs/run_api/replay").json() == [{"ok": True}]
    assert client.get("/metrics").json()["steps"] >= 1
