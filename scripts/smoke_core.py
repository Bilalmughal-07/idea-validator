"""Exercise a disposable deployment through its public gateway and real service dependencies."""

from __future__ import annotations

import argparse
import json
from uuid import uuid4

import httpx

from schemas import RunStartedResponse, RunStatus, RunStatusResponse, StudentProfile, TokenResponse


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def smoke(base_url: str, niche: str) -> dict[str, int | float | str]:
    credentials = {
        "email": f"smoke-{uuid4().hex}@example.com",
        "password": f"Disposable-{uuid4().hex}",
    }
    with httpx.Client(base_url=base_url, timeout=20, follow_redirects=True) as client:
        client.get("/ready").raise_for_status()
        ui = client.get("/").raise_for_status()
        require(ui.url.path == "/ui/" and "Idea Validator" in ui.text, "UI did not load")
        client.get("/ui/app.js").raise_for_status()
        client.get("/ui/styles.css").raise_for_status()

        registered = TokenResponse.model_validate(
            client.post("/auth/register", json=credentials).raise_for_status().json()
        )
        logged_in = TokenResponse.model_validate(
            client.post("/auth/login", json=credentials).raise_for_status().json()
        )
        require(
            registered.user.user_id == logged_in.user.user_id, "Login returned a different user"
        )
        client.headers["Authorization"] = f"Bearer {logged_in.access_token}"
        settings = {
            "skills": ["python", "research"],
            "hours_per_week": 12,
            "weeks_available": 12,
            "team_size": 2,
            "compute": "laptop",
            "goal": "portfolio",
            "interests": [niche],
        }
        saved = StudentProfile.model_validate(
            client.put("/profile", json=settings).raise_for_status().json()
        )
        profile = StudentProfile.model_validate(client.get("/profile").raise_for_status().json())
        require(saved == profile, "The profile readback differs from the saved profile")
        require(profile.hours_per_week == 12, "The saved profile has the wrong weekly hours")

        payload = {"profile": profile.model_dump(mode="json"), "niche": niche, "deep_search": True}
        started = RunStartedResponse.model_validate(
            client.post("/discover", json=payload).raise_for_status().json()
        )
        run_path = f"/runs/{started.run_id}"
        waiting = RunStatusResponse.model_validate(client.get(run_path).raise_for_status().json())
        require(waiting.status == RunStatus.WAITING_FOR_APPROVAL, "Run did not pause for approval")
        require(waiting.result is None and waiting.spent_usd == 0, "Run executed before approval")
        require(waiting.pending_cost_usd == 0.05, "Approval estimate was missing or incorrect")
        approved = client.post(f"{run_path}/approve", json={"decision": "approve"})
        complete = RunStatusResponse.model_validate(approved.raise_for_status().json())
        require(complete.status == RunStatus.COMPLETED, "Approved run did not complete")
        result, verdict = complete.result, complete.verdict
        if result is None or verdict is None:
            raise RuntimeError(
                "No verdict was returned. Load a corpus with evidence for the niche."
            )
        citations = {item.evidence_id for item in result.evidence}
        require(len(verdict.scores) == 6 and bool(citations), "Verdict lacks scores or evidence")
        require(
            all(
                score.evidence_ids and set(score.evidence_ids) <= citations
                for score in verdict.scores
            ),
            "At least one dimension lacks a citation in the retrieved evidence",
        )
        trace = client.get(f"{run_path}/trace").raise_for_status().json()
        require(
            {"retrieval", "scoring", "verdict"} <= {record["agent"] for record in trace},
            "Trace is missing a pipeline stage",
        )
        return {
            "verdict": verdict.verdict.value,
            "scores": len(verdict.scores),
            "evidence_items": len(citations),
            "trace_records": len(trace),
            "approved_estimate_usd": waiting.pending_cost_usd,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="URL of an isolated test gateway")
    parser.add_argument("--niche", default="education")
    args = parser.parse_args()
    print(json.dumps(smoke(args.base_url, args.niche), sort_keys=True))


if __name__ == "__main__":
    main()
