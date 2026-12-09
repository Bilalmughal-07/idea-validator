"""Exercise a disposable deployment through its public gateway and real service dependencies."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from uuid import uuid4

import httpx

from schemas import RunStartedResponse, RunStatus, RunStatusResponse, StudentProfile, TokenResponse


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def smoke(
    base_url: str, niche: str, *, api_prefix: str = "", require_m10: bool = False,
) -> dict[str, int | float | str]:
    credentials = {
        "email": f"smoke-{uuid4().hex}@example.com",
        "password": f"Disposable-{uuid4().hex}",
    }
    timeout = float(os.getenv("ORCHESTRATION_TIMEOUT_SECONDS", "15")) + 5
    with httpx.Client(base_url=base_url, timeout=timeout, follow_redirects=True) as client:
        client.get(f"{api_prefix}/ready").raise_for_status()
        ui = client.get("/").raise_for_status()
        require(ui.url.path == "/ui/" and "Idea Validator" in ui.text, "UI did not load")
        client.get("/ui/app.js").raise_for_status()
        client.get("/ui/styles.css").raise_for_status()

        registered = TokenResponse.model_validate(
            client.post(f"{api_prefix}/auth/register", json=credentials).raise_for_status().json()
        )
        logged_in = TokenResponse.model_validate(
            client.post(f"{api_prefix}/auth/login", json=credentials).raise_for_status().json()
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
            client.put(f"{api_prefix}/profile", json=settings).raise_for_status().json()
        )
        profile = StudentProfile.model_validate(
            client.get(f"{api_prefix}/profile").raise_for_status().json()
        )
        require(saved == profile, "The profile readback differs from the saved profile")
        require(profile.hours_per_week == 12, "The saved profile has the wrong weekly hours")

        payload = {"profile": profile.model_dump(mode="json"), "niche": niche, "deep_search": True}
        started = RunStartedResponse.model_validate(
            client.post(f"{api_prefix}/discover", json=payload).raise_for_status().json()
        )
        run_path = f"{api_prefix}/runs/{started.run_id}"
        waiting = RunStatusResponse.model_validate(client.get(run_path).raise_for_status().json())
        require(waiting.status == RunStatus.WAITING_FOR_APPROVAL, "Run did not pause for approval")
        require(waiting.result is None and waiting.spent_usd == 0, "Run executed before approval")
        require(waiting.pending_cost_usd == 0.05, "Approval estimate was missing or incorrect")
        discover_started = monotonic()
        approved = client.post(f"{run_path}/approve", json={"decision": "approve"})
        complete = RunStatusResponse.model_validate(approved.raise_for_status().json())
        discover_seconds = round(monotonic() - discover_started, 2)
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
        report: dict[str, str | int | float] = {
            "verdict": verdict.verdict.value,
            "scores": len(verdict.scores),
            "evidence_items": len(citations),
            "trace_records": len(trace),
            "approved_estimate_usd": waiting.pending_cost_usd,
            "discover_seconds": discover_seconds,
        }
        if require_m10:
            report["discover_backend"] = require_primary_scores(complete, trace)
            validate_started = monotonic()
            validation = RunStartedResponse.model_validate(
                client.post(
                    f"{api_prefix}/validate",
                    json={
                        "profile": profile.model_dump(mode="json"),
                        "idea": "Help part-time students plan study around changing work shifts.",
                    },
                ).raise_for_status().json()
            )
            validate_path = f"{api_prefix}/runs/{validation.run_id}"
            validated = RunStatusResponse.model_validate(
                client.get(validate_path).raise_for_status().json()
            )
            require(validated.status == RunStatus.COMPLETED, "Validate did not complete")
            validation_trace = client.get(f"{validate_path}/trace").raise_for_status().json()
            report["validate_backend"] = require_primary_scores(validated, validation_trace)
            report["validate_seconds"] = round(monotonic() - validate_started, 2)
        return report


def require_primary_scores(
    run: RunStatusResponse, trace: list[dict[str, object]],
) -> str:
    result, verdict = run.result, run.verdict
    if result is None or verdict is None or len(verdict.scores) != 6:
        raise RuntimeError(f"{run.kind.value} did not return six scores")
    citations = {item.evidence_id for item in result.evidence}
    require(
        all(
            score.evidence_ids and set(score.evidence_ids) <= citations
            for score in verdict.scores
        ),
        f"{run.kind.value} returned a score without valid evidence",
    )
    primary = "fine-tuned-lora@m10"
    require(
        result.backend == primary and not result.fallback_used,
        f"{run.kind.value} used {result.backend} instead of {primary}",
    )
    scoring_steps = [record for record in trace if record.get("agent") == "scoring"]
    require(
        bool(scoring_steps) and all(record.get("model") == primary for record in scoring_steps),
        f"{run.kind.value} used a fallback in its scoring trace",
    )
    return primary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True, help="URL of an isolated test gateway")
    parser.add_argument("--niche", default="education")
    parser.add_argument("--api-prefix", default="", choices=("", "/api"))
    parser.add_argument("--require-m10", action="store_true")
    parser.add_argument("--replica-url", help="URL of a second gateway and orchestration client")
    args = parser.parse_args()
    print(json.dumps(smoke(
        args.base_url, args.niche, api_prefix=args.api_prefix, require_m10=args.require_m10,
    ), sort_keys=True))
    if args.replica_url:
        print(json.dumps(verify_replica_consistency(args.base_url, args.replica_url)))
        print(json.dumps(verify_live_approval_stream(args.base_url, args.replica_url)))


def verify_replica_consistency(first: str, second: str) -> dict[str, int | str]:
    """Run two independent HTTP clients against the same approval checkpoint."""

    profile = {
        "user_id": "replica-smoke-test",
        "skills": ["python"],
        "hours_per_week": 10,
        "weeks_available": 12,
        "team_size": 1,
        "compute": "laptop",
        "goal": "portfolio",
    }
    with (
        httpx.Client(base_url=first, timeout=45) as left,
        httpx.Client(base_url=second, timeout=45) as right,
    ):
        right.get("/ready").raise_for_status()
        started = left.post(
            "/discover", json={"profile": profile, "niche": "education", "deep_search": True}
        ).raise_for_status().json()
        path = f"/runs/{started['run_id']}"
        original = left.get(path).raise_for_status().json()
        require(original["status"] == "waiting_for_approval", "First replica did not pause")
        require(
            right.get(path).raise_for_status().json() == original,
            "Replicas disagree before approval",
        )

        with ThreadPoolExecutor(max_workers=2) as executor:
            approval_a = executor.submit(left.post, path + "/approve", json={"decision": "approve"})
            approval_b = executor.submit(
                right.post, path + "/approve", json={"decision": "approve"}
            )
            approvals = sorted(
                [approval_a.result(), approval_b.result()],
                key=lambda response: response.status_code,
            )
        require([r.status_code for r in approvals] == [200, 409], "Exactly one approval must win")
        final = approvals[0].json()
        require(final["status"] == "completed" and final["result"], "Approved run did not complete")
        require(left.get(path).raise_for_status().json() == final, "First replica lost the result")
        require(
            right.get(path).raise_for_status().json() == final, "Second replica lost the result"
        )

        trace_a = left.get(path + "/trace").raise_for_status().json()
        trace_b = right.get(path + "/trace").raise_for_status().json()
        require(bool(trace_a) and trace_a == trace_b, "Replicas disagree on the stored trace")
        return {
            "replicas": 2,
            "approval_rejected": 1,
            "trace_steps": len(trace_a),
            "status": final["status"],
        }


def verify_live_approval_stream(first: str, second: str) -> dict[str, int | str]:
    """Follow live SSE from a different gateway and approve while it remains open."""

    profile = {
        "user_id": "stream-smoke-test",
        "skills": ["python"],
        "hours_per_week": 10,
        "weeks_available": 12,
        "team_size": 1,
        "compute": "laptop",
        "goal": "portfolio",
    }
    with (
        httpx.Client(base_url=first, timeout=45) as primary,
        httpx.Client(base_url=second, timeout=45) as follower,
        ThreadPoolExecutor(max_workers=1) as executor,
    ):
        started = primary.post(
            "/discover",
            json={
                "profile": profile,
                "niche": "education",
                "deep_search": True,
                "live_events": True,
            },
        ).raise_for_status().json()
        require(started["status"] == "queued", "The live run was not queued")
        path = f"/runs/{started['run_id']}"
        pending = None
        tools: set[str] = set()
        event_name = ""
        terminal = False
        ending = False
        with follower.stream(
            "GET", path + "/events?follow=1", headers={"accept": "text/event-stream"}
        ) as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if line.startswith("event: "):
                    event_name = line[7:]
                if not line.startswith("data: "):
                    continue
                body = json.loads(line[6:])
                if event_name == "run_event" and body.get("tool"):
                    tools.add(body["tool"])
                if event_name == "run_state" and body["status"] == "waiting_for_approval":
                    require(not tools, "A tool started before approval")
                    require(body["pending_cost_usd"] == 0.05, "Approval estimate was missing")
                    if pending is None:
                        pending = executor.submit(
                            primary.post, path + "/approve", json={"decision": "approve"}
                        )
                if event_name == "run_state" and body["status"] == "completed":
                    terminal = True
                if event_name == "end":
                    ending = True
                    break
        require(pending is not None, "The stream never reported an approval wait")
        assert pending is not None
        pending.result().raise_for_status()
        require(terminal and ending, "The stream never delivered the completed state")
        require({"search_kb", "score", "verdict"} <= tools, "The stream is missing tool activity")
        return {"live_status": "completed", "tools_reported": len(tools), "streamed_approval": 1}


if __name__ == "__main__":
    main()
