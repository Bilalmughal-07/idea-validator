from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from threading import Barrier, Event
from uuid import uuid4

import pytest
from sqlalchemy import update

from schemas import (
    ApprovalRequest,
    ClarificationAnswer,
    DiscoverRequest,
    EvidenceItem,
    RunKind,
    RunStatus,
    RunStatusResponse,
    ValidateRequest,
)
from services.gateway.src import runs
from services.gateway.src.internal import ClarificationConflict
from services.gateway.src.pipeline import GatewayPipeline, PipelineDependencies
from services.gateway.src.runs import ApprovalConflict, RunLifecycle
from services.profile.src.db import build_engine, build_session_factory, init_database
from services.profile.src.models import RunStateRecord
from services.profile.src.run_repository import RunData, SqlRunRepository
from services.scoring.src.backends import ModelRouter
from services.verdict.src.engine import VerdictEngine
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


def test_live_tool_event_is_persisted_before_retrieval_has_returned(database_url: str) -> None:
    searching = Event()
    finish = Event()

    class SlowRetrieval:
        def search(self, query: str, *, top_k: int = 5) -> list[EvidenceItem]:
            searching.set()
            assert finish.wait(10)
            return []

    dependencies = PipelineDependencies(SlowRetrieval(), ModelRouter(), VerdictEngine())
    pipeline = GatewayPipeline(dependencies)
    first_engine = build_engine(database_url)
    second_engine = build_engine(database_url)
    try:
        first = RunLifecycle(SqlRunRepository(build_session_factory(first_engine)), pipeline)
        second = RunLifecycle(SqlRunRepository(build_session_factory(second_engine)))
        queued = first.enqueue(
            RunKind.DISCOVER, DiscoverRequest.model_validate({**payload(), "live_events": True})
        )
        assert queued.status == RunStatus.QUEUED
        with ThreadPoolExecutor(max_workers=1) as executor:
            worker = executor.submit(first.execute_queued, queued.run_id)
            try:
                assert searching.wait(10)
                current = second.status(queued.run_id)
                assert current is not None and current.status == RunStatus.RUNNING
                assert current.result is None
                assert current.events[-1].agent == "retrieval"
                assert current.events[-1].tool == "search_kb"
            finally:
                finish.set()
            worker.result(timeout=10)
        completed = second.status(queued.run_id)
        assert completed is not None and completed.status == RunStatus.COMPLETED
        assert completed.events[: len(current.events)] == current.events
    finally:
        first_engine.dispose()
        second_engine.dispose()


def test_trace_read_does_not_depend_on_the_request_schema(database_url: str) -> None:
    engine = build_engine(database_url)
    sessions = build_session_factory(engine)
    repository = SqlRunRepository(sessions)
    try:
        started = RunLifecycle(repository).start(
            RunKind.DISCOVER, DiscoverRequest.model_validate(payload())
        )
        saved = repository.get(started.run_id)
        assert saved is not None and saved.data.trace
        stored_payload = saved.data.model_dump(mode="json")
        stored_payload["request"]["future_request_property"] = True
        with sessions.begin() as session:
            session.execute(
                update(RunStateRecord)
                .where(RunStateRecord.run_id == started.run_id)
                .values(payload=stored_payload)
            )

        assert repository.trace(started.run_id) == saved.data.trace
        assert repository.trace("unknown-run-id") is None
    finally:
        engine.dispose()


def test_two_replicas_cannot_both_answer_a_clarification(database_url: str) -> None:
    first_engine = build_engine(database_url)
    second_engine = build_engine(database_url)
    first = RunLifecycle(SqlRunRepository(build_session_factory(first_engine)))
    second = RunLifecycle(SqlRunRepository(build_session_factory(second_engine)))
    try:
        started = first.start(
            RunKind.VALIDATE, ValidateRequest.model_validate({**payload(), "idea": "An app"})
        )
        assert started.status == RunStatus.WAITING_FOR_ANSWER
        race = Barrier(2, timeout=10)

        def answer(lifecycle: RunLifecycle, audience: str) -> bool:
            race.wait()
            try:
                result = lifecycle.answer(
                    started.run_id,
                    ClarificationAnswer(audience=audience, problem="plan classes around shifts"),
                )
            except ClarificationConflict:
                return False
            assert result is not None and result.status == RunStatus.COMPLETED
            return True

        with ThreadPoolExecutor(max_workers=2) as executor:
            a = executor.submit(answer, first, "part-time students")
            b = executor.submit(answer, second, "working teachers")
            assert sorted([a.result(), b.result()]) == [False, True]
        final = second.get(started.run_id)
        assert final is not None and final.clarification is not None
        assert final.snapshot.result is not None
        assert final.clarification.audience in final.snapshot.result.query
        assert first.get(started.run_id) == final
    finally:
        first_engine.dispose()
        second_engine.dispose()
