"""Verify the rubric fixes against an isolated loopback Compose preview."""

from __future__ import annotations

import argparse
import json
from typing import Any, cast
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

IDEA = "Help part-time students plan study around work shifts"


def exercise(client: httpx.Client) -> dict[str, Any]:
    assert client.get("/ready").raise_for_status().json()["status"] == "ready"
    assert "Run trace" in client.get("/ui/").raise_for_status().text
    assert "ideaValidatorConfig" in client.get("/ui/runtime-config.js").raise_for_status().text
    credentials = {"email": f"preview-{uuid4().hex}@example.com", "password": uuid4().hex}
    auth = client.post("/auth/register", json=credentials).raise_for_status().json()
    settings = {
        "skills": ["python", "research"], "hours_per_week": 1, "weeks_available": 1, "team_size": 1,
        "compute": "laptop", "goal": "portfolio", "interests": ["education"],
    }
    client.headers["authorization"] = f"Bearer {auth['access_token']}"
    profile = client.put("/profile", json=settings).raise_for_status().json()

    def validate(**fields: Any) -> dict[str, Any]:
        start = client.post(
            "/validate", json={"profile": profile, "idea": IDEA, **fields},
        ).raise_for_status().json()
        run = cast(dict[str, Any], client.get(f"/runs/{start['run_id']}").raise_for_status().json())
        assert run["status"] == "completed" and run["verdict"]
        return run

    def trace_for(run_id: str) -> list[dict[str, Any]]:
        response = client.get(f"/runs/{run_id}/trace").raise_for_status()
        return cast(list[dict[str, Any]], response.json())

    first = validate()
    repeated = validate()
    assert first["verdict"]["gates"]["feasibility"] == "fail"
    assert first["verdict"]["verdict"] == "NO-GO"
    assert first["run_id"] != repeated["run_id"]
    assert not trace_for(first["run_id"])[-1]["cache_hit"]
    repeat_trace = trace_for(repeated["run_id"])
    assert repeat_trace[-1]["cache_hit"] and repeat_trace[-1]["run_id"] == repeated["run_id"]
    assert any(step["output"].get("rubric_versions") for step in repeat_trace)
    with httpx.Client(base_url=client.base_url, timeout=10) as anonymous:
        assert anonymous.get(f"/runs/{first['run_id']}/trace").status_code == 401

    revision = client.post(
        f"/runs/{first['run_id']}/what-if",
        json={"proposal_index": 0, "revised_idea": IDEA, "estimated_build_hours": 1},
    ).raise_for_status().json()
    updated = client.get(f"/runs/{revision['run_id']}").raise_for_status().json()
    assert updated["verdict"]["gates"]["feasibility"] == "pass"
    assert updated["verdict"]["version"] == 2
    assert trace_for(updated["run_id"])[0]["output"]["reused_steps"] == ["retrieval", "scoring"]

    profile = client.put(
        "/profile", json={**settings, "hours_per_week": 40},
    ).raise_for_status().json()
    edited = validate()
    assert edited["verdict"]["gates"]["feasibility"] == "pass"
    assert not trace_for(edited["run_id"])[-1]["cache_hit"]

    risk = validate(risk_blocker="Required consent is unavailable")
    assert risk["verdict"]["gates"]["risk"] == "fail"
    duplicate = validate(duplicate_product="Existing Shift Planner")
    assert duplicate["verdict"]["gates"]["duplicate"] == "fail"

    rejected = client.post("/validate", json={"profile": profile, "idea": "a"})
    assert rejected.status_code == 422
    limited = None
    for _ in range(26):
        response = client.post("/auth/login", json={})
        if response.status_code == 429:
            limited = response
            break
        assert response.status_code == 422
    assert limited is not None and int(limited.headers["retry-after"]) > 0
    assert client.get("/ready").status_code == 200
    return {
        "profile_edit_changed_feasibility": True,
        "repeat_decision_redis_cache_hit": True, "profile_edit_cache_miss": True,
        "local_trace_requires_account": True, "trace_rubric_versions_visible": True,
        "what_if_version": updated["verdict"]["version"],
        "what_if_reused": trace_for(updated["run_id"])[0]["output"]["reused_steps"],
        "risk_gate": risk["verdict"]["gates"]["risk"],
        "duplicate_gate": duplicate["verdict"]["gates"]["duplicate"],
        "invalid_input_http": rejected.status_code, "rate_limit_http": limited.status_code,
        "rate_limit_retry_after": int(limited.headers["retry-after"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:18510")
    args = parser.parse_args()
    if urlsplit(args.base_url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("use an isolated loopback preview")
    with httpx.Client(base_url=args.base_url, timeout=45, trust_env=False) as client:
        print(json.dumps(exercise(client), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
