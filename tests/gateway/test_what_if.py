import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from schemas import (
    ChallengeAdjustment,
    ClaimReview,
    GateResult,
    ObjectionApplication,
    RunKind,
    ValidateRequest,
    WhatIfApplication,
)
from services.gateway.src import main
from services.gateway.src.internal import RevisionConflict
from services.gateway.src.runs import RunLifecycle
from services.profile.src.db import build_engine, build_session_factory, init_database
from services.profile.src.run_repository import SqlRunRepository
from tests.gateway.test_api import FakeProfileClient
from tests.gateway.test_pipeline import StaticProvider, evidence, pipeline, profile


@pytest.fixture
def lifecycle(tmp_path: Path) -> RunLifecycle:
    url = os.getenv("TEST_RUN_DATABASE_URL") or f"sqlite:///{(tmp_path / 'runs.db').as_posix()}"
    engine = build_engine(url)
    init_database(engine)
    return RunLifecycle(
        SqlRunRepository(build_session_factory(engine)),
        pipeline(StaticProvider(evidence()[:1])),
    )


def test_what_if_creates_a_persisted_version_and_rechecks_evidence(
    lifecycle: RunLifecycle,
) -> None:
    first = lifecycle.start(
        RunKind.VALIDATE,
        ValidateRequest(
            profile=profile(), idea="Help part-time students plan study around work shifts",
            owner_id="u_pipeline",
        ),
    )
    original = lifecycle.status(first.run_id)
    assert original is not None and original.verdict is not None
    assert original.verdict.what_would_make_go
    proposal = original.verdict.what_would_make_go[0]
    revised = lifecycle.apply_what_if(
        first.run_id,
        WhatIfApplication(
            proposal_index=0,
            revised_idea="Help part-time students plan study with peer accountability sessions",
        ),
    )
    assert revised is not None
    lifecycle.execute_queued(revised.run_id)
    second = lifecycle.status(revised.run_id)
    assert second is not None and second.verdict is not None
    assert second.parent_run_id == first.run_id
    assert second.applied_change == proposal.change
    assert second.owner_id == "u_pipeline"
    assert second.verdict.idea_id == original.verdict.idea_id
    assert second.verdict.version == 2
    assert second.verdict.run_id == revised.run_id
    assert second.verdict.verdict.value == "INSUFFICIENT_EVIDENCE"
    assert second.result is not None
    evidence_ids = {source.evidence_id for source in second.result.evidence}
    assert all(
        evidence_id in evidence_ids
        for score in second.verdict.scores for evidence_id in score.evidence_ids
    )
    assert lifecycle.status(first.run_id) == original
    assert [snapshot.verdict.version for snapshot in lifecycle.versions(revised.run_id) or []
            if snapshot.verdict] == [1, 2]


def test_estimate_only_what_if_reuses_retrieval_and_scores(tmp_path: Path) -> None:
    engine = build_engine(f"sqlite:///{(tmp_path / 'estimate.db').as_posix()}")
    init_database(engine)
    lifecycle = RunLifecycle(
        SqlRunRepository(build_session_factory(engine)), pipeline(StaticProvider()),
    )
    original = lifecycle.start(RunKind.VALIDATE, ValidateRequest(
        profile=profile(), idea="Study planner for part-time students", estimated_build_hours=300,
    ))
    first = lifecycle.status(original.run_id)
    assert first is not None and first.verdict is not None
    assert first.verdict.gates.feasibility == GateResult.FAIL
    second = lifecycle.apply_what_if(original.run_id, WhatIfApplication(
        proposal_index=0, revised_idea="Study planner for part-time students",
        estimated_build_hours=12,
    ))
    assert second is not None
    revised = lifecycle.status(second.run_id)
    assert revised is not None and revised.verdict is not None
    assert revised.verdict.version == 2
    assert revised.verdict.gates.feasibility == GateResult.PASS
    assert revised.verdict.scores == first.verdict.scores
    trace = lifecycle.trace(second.run_id)
    assert trace and len(trace) == 1
    assert trace[0].output["reused_steps"] == ["retrieval", "scoring"]


def test_parallel_revisions_create_one_child(lifecycle: RunLifecycle) -> None:
    first = lifecycle.start(
        RunKind.VALIDATE,
        ValidateRequest(
            profile=profile(), idea="Help part-time students plan study around work shifts",
            owner_id="u_pipeline",
        ),
    )
    application = WhatIfApplication(
        proposal_index=0,
        revised_idea="Help part-time students plan study with peer accountability sessions",
    )

    def apply() -> object:
        try:
            return lifecycle.apply_what_if(first.run_id, application)
        except RevisionConflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        children = list(pool.map(lambda _: apply(), range(2)))
    assert sum(child is not None for child in children) == 1


def test_gateway_requires_owner_and_keeps_version_fields_server_controlled(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    auth = FakeProfileClient()
    monkeypatch.setattr(main, "profile_client", auth)
    monkeypatch.setattr(main, "runs", lifecycle)
    client = TestClient(main.app)
    headers = {"authorization": "Bearer token"}
    initial = client.post(
        "/validate", headers=headers,
        json={
            "profile": auth.profile.model_dump(mode="json"),
            "idea": "Help part-time students plan study around work shifts",
            "version": 99,
            "owner_id": "somebody_else",
            "idea_card_id": "forged_idea",
        },
    )
    assert initial.status_code == 202
    run_id = initial.json()["run_id"]
    first = client.get(f"/runs/{run_id}").json()
    assert first["owner_id"] == auth.profile.user_id
    assert first["verdict"]["version"] == 1
    assert first["verdict"]["idea_id"] != "forged_idea"
    application = {
        "proposal_index": 0,
        "revised_idea": "Help part-time students plan study with peer accountability sessions",
    }
    assert client.post(f"/runs/{run_id}/what-if", json=application).status_code == 401
    revised = client.post(f"/runs/{run_id}/what-if", json=application, headers=headers)
    assert revised.status_code == 202
    second = client.get(f"/runs/{revised.json()['run_id']}").json()
    assert second["verdict"]["version"] == 2
    assert second["parent_run_id"] == run_id
    history = client.get(f"/runs/{revised.json()['run_id']}/versions", headers=headers)
    assert history.status_code == 200
    assert [item["verdict"]["version"] for item in history.json()] == [1, 2]
    assert client.get(f"/runs/{run_id}/versions").status_code == 401
    repeated = client.post(f"/runs/{run_id}/what-if", json=application, headers=headers)
    assert repeated.status_code == 409


def test_owned_history_and_comparison_require_two_distinct_ideas(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    auth = FakeProfileClient()
    monkeypatch.setattr(main, "profile_client", auth)
    monkeypatch.setattr(main, "runs", lifecycle)
    client = TestClient(main.app)
    headers = {"authorization": "Bearer token"}
    request = {"profile": auth.profile.model_dump(mode="json")}
    first = client.post(
        "/validate", json={**request, "idea": "Help students plan study around work shifts"},
        headers=headers,
    )
    second = client.post(
        "/validate", json={**request, "idea": "Help tutors share lesson plans with parents"},
        headers=headers,
    )
    assert first.status_code == second.status_code == 202
    first_id, second_id = first.json()["run_id"], second.json()["run_id"]
    assert client.get("/history").status_code == 401
    history = client.get("/history", headers=headers)
    assert history.status_code == 200
    assert {first_id, second_id} <= {run["run_id"] for run in history.json()}
    comparison = client.get(
        "/compare", params={"left": first_id, "right": second_id}, headers=headers,
    )
    assert comparison.status_code == 200
    assert comparison.json()["left"]["verdict"]["idea_id"] != (
        comparison.json()["right"]["verdict"]["idea_id"]
    )
    assert len(comparison.json()["left"]["verdict"]["scores"]) == 6
    assert len(comparison.json()["right"]["verdict"]["scores"]) == 6
    assert client.get(
        "/compare", params={"left": first_id, "right": first_id}, headers=headers,
    ).status_code == 409
    assert client.get(
        "/compare", params={"left": first_id, "right": second_id},
    ).status_code == 401
    other = lifecycle.start(
        RunKind.VALIDATE,
        ValidateRequest(
            profile=profile(), idea="Help students find lab equipment", owner_id="other",
        ),
    )
    assert client.get(
        "/compare", params={"left": first_id, "right": other.run_id}, headers=headers,
    ).status_code == 403
    assert other.run_id not in {run["run_id"] for run in history.json()}


def test_discover_is_saved_only_under_authenticated_owner(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    auth = FakeProfileClient()
    monkeypatch.setattr(main, "profile_client", auth)
    monkeypatch.setattr(main, "runs", lifecycle)
    client = TestClient(main.app)
    headers = {"authorization": "Bearer token"}
    request = {"profile": auth.profile.model_dump(mode="json"), "niche": "education"}
    saved = client.post("/discover", json={**request, "owner_id": "forged"}, headers=headers)
    assert saved.status_code == 202
    assert client.get(f"/runs/{saved.json()['run_id']}").json()["owner_id"] == auth.profile.user_id
    anonymous = client.post("/discover", json=request)
    assert anonymous.status_code == 202
    ids = {run["run_id"] for run in client.get("/history", headers=headers).json()}
    assert saved.json()["run_id"] in ids
    assert anonymous.json()["run_id"] not in ids


def test_challenge_uses_only_stored_score_citations_and_preserves_m11_verdict(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    auth = FakeProfileClient()
    monkeypatch.setattr(main, "profile_client", auth)
    monkeypatch.setattr(main, "runs", lifecycle)
    monkeypatch.setattr(main, "guardrails", None)
    client = TestClient(main.app)
    headers = {"authorization": "Bearer token"}
    started = client.post(
        "/validate", headers=headers,
        json={
            "profile": auth.profile.model_dump(mode="json"),
            "idea": "Help students plan study around work shifts",
        },
    )
    assert started.status_code == 202
    run_id = started.json()["run_id"]
    original = client.get(f"/runs/{run_id}").json()
    dimension = original["verdict"]["scores"][0]["dimension"]
    cited_ids = original["verdict"]["scores"][0]["evidence_ids"]
    reviewed = client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={"idea_id": original["verdict"]["idea_id"], "dimension": dimension},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["claim"] == original["verdict"]["scores"][0]["reason"]
    assert reviewed.json()["evidence_ids"] == cited_ids
    assert client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={"idea_id": original["verdict"]["idea_id"], "dimension": dimension,
              "evidence": {"fake": "yes"}},
    ).status_code == 422
    assert client.post(
        f"/runs/{run_id}/challenge",
        json={"idea_id": original["verdict"]["idea_id"], "dimension": dimension},
    ).status_code == 401
    assert client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={"idea_id": "not_in_run", "dimension": dimension},
    ).status_code == 404
    stored = client.get(f"/runs/{run_id}").json()
    assert stored["verdict"] == original["verdict"]
    assert stored["challenge_reviews"][0]["claim"] == reviewed.json()["claim"]
    assert stored["challenge_reviews"][0]["action"] == reviewed.json()["action"]

    checkpoint = lifecycle.repository.get(run_id)
    assert checkpoint is not None and checkpoint.data.snapshot.verdict is not None
    verdict = checkpoint.data.snapshot.verdict
    scores = [
        score.model_copy(update={"reason": "Customers report a painful problem"})
        if score.dimension.value == dimension else score
        for score in verdict.scores
    ]
    adjusted_verdict = verdict.model_copy(update={"scores": scores})
    snapshot = checkpoint.data.snapshot.model_copy(update={"verdict": adjusted_verdict})
    assert lifecycle.repository.replace(
        checkpoint, checkpoint.data.model_copy(update={"snapshot": snapshot}),
    ) is not None
    defended = client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={"idea_id": verdict.idea_id, "dimension": dimension},
    )
    assert defended.status_code == 200
    assert defended.json()["action"] == "keep"
    assert defended.json()["accepted"] is True
    assert defended.json()["adjustment"]["score_reduction"] == 0.5
    changed = lifecycle.repository.get(run_id)
    assert changed is not None and changed.data.snapshot.verdict is not None
    disputed_scores = [
        score.model_copy(update={"reason": "Guaranteed monthly revenue"})
        if score.dimension.value == dimension else score
        for score in changed.data.snapshot.verdict.scores
    ]
    disputed_verdict = changed.data.snapshot.verdict.model_copy(update={"scores": disputed_scores})
    disputed_snapshot = changed.data.snapshot.model_copy(update={"verdict": disputed_verdict})
    assert lifecycle.repository.replace(
        changed, changed.data.model_copy(update={"snapshot": disputed_snapshot}),
    ) is not None
    removed = client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={"idea_id": verdict.idea_id, "dimension": dimension},
    )
    assert removed.status_code == 200
    assert removed.json()["action"] == "remove"
    assert removed.json()["accepted"] is False
    assert "guaranteed" in removed.json()["missing_terms"]
    persisted = client.get(f"/runs/{run_id}").json()
    assert persisted["challenge_reviews"][0]["action"] == "remove"
    assert persisted["challenge_reviews"][0]["claim"] == "Guaranteed monthly revenue"
    assert persisted["verdict"]["scores"][0]["reason"] == "Guaranteed monthly revenue"


def test_supported_objection_creates_m11_only_versions_and_caps_score_reduction(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    auth = FakeProfileClient()
    monkeypatch.setattr(main, "profile_client", auth)
    monkeypatch.setattr(main, "runs", lifecycle)
    monkeypatch.setattr(main, "guardrails", None)
    client = TestClient(main.app)
    headers = {"authorization": "Bearer token"}
    started = client.post(
        "/validate", headers=headers,
        json={
            "profile": auth.profile.model_dump(mode="json"),
            "idea": "Help students plan study around work shifts",
        },
    )
    assert started.status_code == 202
    run_id = started.json()["run_id"]
    first = client.get(f"/runs/{run_id}").json()
    score = first["verdict"]["scores"][0]
    objection = {
        "idea_id": first["verdict"]["idea_id"],
        "dimension": score["dimension"],
        "objection": "Customers report a painful problem",
    }
    assert client.post(f"/runs/{run_id}/challenge", json=objection).status_code == 401
    unsupported = client.post(
        f"/runs/{run_id}/challenge", headers=headers,
        json={**objection, "objection": "Guaranteed monthly revenue"},
    )
    assert unsupported.status_code == 200
    assert unsupported.json()["action"] == "keep"
    assert unsupported.json()["revised_run_id"] is None
    assert client.get(f"/runs/{run_id}").json()["challenge_reviews"][0]["action"] == "keep"

    provider = lifecycle._pipeline.dependencies.evidence_provider
    scorer = lifecycle._pipeline.dependencies.scorer
    monkeypatch.setattr(
        provider, "search", lambda *args, **kwargs: pytest.fail("retrieval repeated"),
    )
    monkeypatch.setattr(scorer, "score", lambda *args, **kwargs: pytest.fail("scoring repeated"))
    parent_id = run_id
    for version in (2, 3, 4):
        accepted = client.post(
            f"/runs/{parent_id}/challenge", headers=headers, json=objection,
        )
        assert accepted.status_code == 200
        assert accepted.json()["accepted"] is True
        assert accepted.json()["action"] == "remove"
        child_id = accepted.json()["revised_run_id"]
        assert child_id and child_id != parent_id
        child = client.get(f"/runs/{child_id}").json()
        assert child["parent_run_id"] == parent_id
        assert child["verdict"]["version"] == version
        assert child["verdict"]["idea_id"] == first["verdict"]["idea_id"]
        assert child["verdict"]["scores"][0]["score"] == max(
            0.0, score["score"] - min(1.0, 0.5 * (version - 1))
        )
        assert child["verdict"]["scores"][0]["confidence"] == max(
            0.0, score["confidence"] - 0.1 * (version - 1)
        )
        assert child["challenge_reviews"][-1]["action"] == "remove"
        assert [item["verdict"]["version"] for item in client.get(
            f"/runs/{child_id}/versions", headers=headers,
        ).json()] == list(range(1, version + 1))
        assert client.post(
            f"/runs/{parent_id}/challenge", headers=headers, json=objection,
        ).status_code == 409
        parent_id = child_id
    assert client.get(f"/runs/{run_id}").json()["verdict"] == first["verdict"]


def test_objection_recomputes_only_m11_from_persisted_inputs(
    lifecycle: RunLifecycle, monkeypatch: pytest.MonkeyPatch,
) -> None:
    started = lifecycle.start(
        RunKind.VALIDATE,
        ValidateRequest(
            profile=profile(), idea="Help students plan study around work shifts",
            owner_id="u_pipeline",
        ),
    )
    original = lifecycle.status(started.run_id)
    assert original is not None and original.verdict is not None
    score = original.verdict.scores[0]
    checkpoint = lifecycle.repository.get(started.run_id)
    assert checkpoint is not None
    stored_input = checkpoint.data.verdict_inputs[original.verdict.idea_id]
    assert score.dimension.value in {item.dimension.value for item in stored_input.scores}
    monkeypatch.setattr(
        lifecycle._pipeline.dependencies.evidence_provider, "search",
        lambda *args, **kwargs: pytest.fail("retrieval repeated"),
    )
    monkeypatch.setattr(
        lifecycle._pipeline.dependencies.scorer, "score",
        lambda *args, **kwargs: pytest.fail("scoring repeated"),
    )
    child = lifecycle.apply_objection(
        started.run_id,
        ObjectionApplication(
            review=ClaimReview(
                idea_id=original.verdict.idea_id,
                dimension=score.dimension,
                claim=score.reason,
                action="remove",
                reason="supported objection",
                evidence_ids=score.evidence_ids,
            ),
            adjustment=ChallengeAdjustment(
                dimension=score.dimension, score_reduction=0.5, confidence_reduction=0.1,
            ),
        ),
    )
    assert child is not None and child.verdict is not None
    assert child.verdict.version == 2
    assert child.verdict.run_id == child.run_id
    assert len(lifecycle.trace(child.run_id) or []) == 1
    assert lifecycle.status(started.run_id) == original
