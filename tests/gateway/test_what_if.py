import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from schemas import RunKind, ValidateRequest, WhatIfApplication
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
    assert {run["run_id"] for run in history.json()} == {first_id, second_id}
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
