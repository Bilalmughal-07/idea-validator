from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest

from schemas import ApprovalRequest, DiscoverRequest, RunKind, RunStatus, RunStatusResponse
from services.gateway.src import runs
from services.gateway.src.runs import ApprovalConflict, RunLifecycle
from services.profile.src.db import build_engine, build_session_factory, init_database
from services.profile.src.run_repository import RunData, SqlRunRepository
from tests.gateway.test_api import payload


@pytest.fixture
def database_url(tmp_path: Path) -> Iterator[str]:
    url = os.getenv("TEST_RUN_DATABASE_URL") or f"sqlite:///{(tmp_path / 'runs.db').as_posix()}"
    engine = build_engine(url)
    init_database(engine)
    engine.dispose()
    yield url


def test_restart_preserves_approval_events_result_and_trace(database_url: str) -> None:
    first_engine = build_engine(database_url)
    first = RunLifecycle(SqlRunRepository(build_session_factory(first_engine)))
    started = first.start(
        RunKind.DISCOVER, DiscoverRequest.model_validate({**payload(), "deep_search": True})
    )
    waiting = first.get(started.run_id)
    assert waiting is not None and waiting.snapshot.status == RunStatus.WAITING_FOR_APPROVAL
    first_engine.dispose()

    second_engine = build_engine(database_url)
    try:
        second = RunLifecycle(SqlRunRepository(build_session_factory(second_engine)))
        assert second.get(started.run_id) == waiting
        final = second.approve(started.run_id, ApprovalRequest(decision="approve"))
        assert final is not None and final.status == RunStatus.COMPLETED
        assert final.events[: len(waiting.snapshot.events)] == waiting.snapshot.events
        completed = second.get(started.run_id)
        assert completed is not None and completed.approval == ApprovalRequest(decision="approve")
        assert completed.trace
    finally:
        second_engine.dispose()

    third_engine = build_engine(database_url)
    try:
        third = RunLifecycle(SqlRunRepository(build_session_factory(third_engine)))
        assert third.get(started.run_id) == completed
        with pytest.raises(ApprovalConflict):
            third.approve(started.run_id, ApprovalRequest(decision="decline"))
    finally:
        third_engine.dispose()


def test_replicas_cannot_both_claim_one_approval(database_url: str) -> None:
    first_engine = build_engine(database_url)
    second_engine = build_engine(database_url)
    first = RunLifecycle(SqlRunRepository(build_session_factory(first_engine)))
    second = RunLifecycle(SqlRunRepository(build_session_factory(second_engine)))
    try:
        started = first.start(
            RunKind.DISCOVER, DiscoverRequest.model_validate({**payload(), "deep_search": True})
        )
        race = Barrier(2, timeout=10)

        def decide(replica: RunLifecycle, decision: ApprovalRequest) -> RunStatus | None:
            race.wait()
            try:
                result = replica.approve(started.run_id, decision)
            except ApprovalConflict:
                return None
            assert result is not None
            return result.status

        with ThreadPoolExecutor(max_workers=2) as executor:
            approved = executor.submit(decide, first, ApprovalRequest(decision="approve"))
            declined = executor.submit(decide, second, ApprovalRequest(decision="decline"))
            statuses = [approved.result(), declined.result()]
        assert statuses.count(None) == 1
        assert first.get(started.run_id) == second.get(started.run_id)
    finally:
        first_engine.dispose()
        second_engine.dispose()


def test_interrupted_run_fails_without_replaying_approval(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = build_engine(database_url)
    try:
        repository = SqlRunRepository(build_session_factory(engine))
        lifecycle = RunLifecycle(repository)
        run_id = f"run_{uuid4().hex}"
        repository.add(
            RunData(
                request=DiscoverRequest.model_validate({**payload(), "deep_search": True}),
                snapshot=RunStatusResponse(
                    run_id=run_id, kind=RunKind.DISCOVER, status=RunStatus.RUNNING
                ),
                approval=ApprovalRequest(decision="approve"),
            )
        )
        monkeypatch.setattr(runs, "RUN_DEADLINE", timedelta(0))

        expired = lifecycle.get(run_id)

        assert expired is not None and expired.snapshot.status == RunStatus.FAILED
        assert len(expired.snapshot.events) == 1
        assert lifecycle.get(run_id) == expired
        with pytest.raises(ApprovalConflict):
            lifecycle.approve(run_id, ApprovalRequest(decision="approve"))
    finally:
        engine.dispose()
