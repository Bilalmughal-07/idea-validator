"""M2 stores the gateway's typed run checkpoints on a shared persistence boundary."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import Any, Protocol

from pydantic import BaseModel, Field, TypeAdapter
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from schemas import (
    ApprovalRequest,
    ClarificationAnswer,
    DiscoverRequest,
    RunStatusResponse,
    TraceRecord,
    ValidateRequest,
    VerdictRequest,
)

from .db import build_engine, build_session_factory
from .models import RunStateRecord

TRACE_RECORDS = TypeAdapter(tuple[TraceRecord, ...])


class RunData(BaseModel):
    request: DiscoverRequest | ValidateRequest
    snapshot: RunStatusResponse
    trace: tuple[TraceRecord, ...] = ()
    verdict_inputs: dict[str, VerdictRequest] = Field(default_factory=dict)
    approval: ApprovalRequest | None = None
    clarification: ClarificationAnswer | None = None
    next_run_id: str | None = None


@dataclass(frozen=True)
class RunVersion:
    revision: int
    updated_at: datetime
    data: RunData


@dataclass(frozen=True)
class RunTotals:
    runs_created: int
    trace_steps: int
    trace_cost_usd: float
    trace_cache_hits: int
    trace_errors: int


class RunRepository(Protocol):
    def add(self, data: RunData) -> RunVersion: ...

    def get(self, run_id: str) -> RunVersion | None: ...

    def trace(self, run_id: str) -> tuple[TraceRecord, ...] | None: ...

    def history(self, owner_id: str) -> list[RunData]: ...

    def replace(self, previous: RunVersion, data: RunData) -> RunVersion | None: ...

    def add_revision(self, parent: RunVersion, child: RunData) -> RunVersion | None: ...

    def totals(self) -> RunTotals: ...

    def recent(self, limit: int) -> list[RunData]: ...

    def check(self) -> None: ...


class MemoryRunRepository:
    """Process-local backend for a standalone development gateway and component tests."""

    def __init__(self) -> None:
        self._runs: dict[str, RunVersion] = {}
        self._lock = Lock()

    def add(self, data: RunData) -> RunVersion:
        version = RunVersion(0, datetime.now(UTC), data)
        with self._lock:
            self._runs[data.snapshot.run_id] = version
        return version

    def get(self, run_id: str) -> RunVersion | None:
        with self._lock:
            return self._runs.get(run_id)

    def trace(self, run_id: str) -> tuple[TraceRecord, ...] | None:
        checkpoint = self.get(run_id)
        return checkpoint.data.trace if checkpoint is not None else None

    def history(self, owner_id: str) -> list[RunData]:
        with self._lock:
            matches = [
                version for version in self._runs.values()
                if version.data.snapshot.owner_id == owner_id
            ]
        matches.sort(
            key=lambda version: (version.updated_at, version.data.snapshot.run_id),
            reverse=True,
        )
        return [version.data for version in matches]

    def replace(self, previous: RunVersion, data: RunData) -> RunVersion | None:
        with self._lock:
            current = self._runs.get(data.snapshot.run_id)
            if current is None or current.revision != previous.revision:
                return None
            version = RunVersion(previous.revision + 1, datetime.now(UTC), data)
            self._runs[data.snapshot.run_id] = version
            return version

    def add_revision(self, parent: RunVersion, child: RunData) -> RunVersion | None:
        with self._lock:
            current = self._runs.get(parent.data.snapshot.run_id)
            if current is None or current.revision != parent.revision or current.data.next_run_id:
                return None
            self._runs[parent.data.snapshot.run_id] = RunVersion(
                parent.revision + 1, datetime.now(UTC),
                parent.data.model_copy(update={"next_run_id": child.snapshot.run_id}),
            )
            created = RunVersion(0, datetime.now(UTC), child)
            self._runs[child.snapshot.run_id] = created
            return created

    def totals(self) -> RunTotals:
        with self._lock:
            runs = tuple(self._runs.values())
        records = [record for run in runs for record in run.data.trace]
        return RunTotals(
            len(runs),
            len(records),
            sum(record.cost_usd for record in records),
            sum(record.cache_hit for record in records),
            sum(record.error is not None for record in records),
        )

    def check(self) -> None:
        pass

    def recent(self, limit: int) -> list[RunData]:
        with self._lock:
            runs = sorted(self._runs.values(), key=lambda run: run.updated_at, reverse=True)
            return [run.data for run in runs[:limit]]


class SqlRunRepository:
    """Persist across replicas with a revision-checked update and short transactions."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    @staticmethod
    def _columns(version: RunVersion) -> dict[str, Any]:
        records = version.data.trace
        return {
            "revision": version.revision,
            "updated_at": version.updated_at,
            "payload": version.data.model_dump(mode="json"),
            "trace_steps": len(records),
            "trace_cost_usd": sum(record.cost_usd for record in records),
            "trace_cache_hits": sum(record.cache_hit for record in records),
            "trace_errors": sum(record.error is not None for record in records),
        }

    def add(self, data: RunData) -> RunVersion:
        version = RunVersion(0, datetime.now(UTC), data)
        with self._sessions.begin() as session:
            session.add(RunStateRecord(run_id=data.snapshot.run_id, **self._columns(version)))
        return version

    def get(self, run_id: str) -> RunVersion | None:
        with self._sessions() as session:
            row = session.get(RunStateRecord, run_id)
            if row is None:
                return None
            updated = row.updated_at
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=UTC)
            return RunVersion(row.revision, updated, RunData.model_validate(row.payload))

    def trace(self, run_id: str) -> tuple[TraceRecord, ...] | None:
        statement = select(RunStateRecord.payload["trace"]).where(RunStateRecord.run_id == run_id)
        with self._sessions() as session:
            row = session.execute(statement).one_or_none()
        return TRACE_RECORDS.validate_python(row[0] or []) if row is not None else None

    def history(self, owner_id: str) -> list[RunData]:
        statement = (
            select(RunStateRecord.payload)
            .where(RunStateRecord.payload["snapshot"]["owner_id"].as_string() == owner_id)
            .order_by(RunStateRecord.updated_at.desc(), RunStateRecord.run_id.desc())
        )
        with self._sessions() as session:
            records = session.scalars(statement).all()
        return [RunData.model_validate(record) for record in records]

    def replace(self, previous: RunVersion, data: RunData) -> RunVersion | None:
        version = RunVersion(previous.revision + 1, datetime.now(UTC), data)
        statement = (
            update(RunStateRecord)
            .where(
                RunStateRecord.run_id == data.snapshot.run_id,
                RunStateRecord.revision == previous.revision,
            )
            .values(**self._columns(version))
            .returning(RunStateRecord.run_id)
        )
        with self._sessions.begin() as session:
            changed = session.scalar(statement)
        return version if changed is not None else None

    def add_revision(self, parent: RunVersion, child: RunData) -> RunVersion | None:
        updated = RunVersion(
            parent.revision + 1, datetime.now(UTC),
            parent.data.model_copy(update={"next_run_id": child.snapshot.run_id}),
        )
        created = RunVersion(0, datetime.now(UTC), child)
        statement = (
            update(RunStateRecord)
            .where(
                RunStateRecord.run_id == parent.data.snapshot.run_id,
                RunStateRecord.revision == parent.revision,
                RunStateRecord.payload["next_run_id"].as_string().is_(None),
            )
            .values(**self._columns(updated))
            .returning(RunStateRecord.run_id)
        )
        with self._sessions.begin() as session:
            if session.scalar(statement) is None:
                return None
            session.add(RunStateRecord(run_id=child.snapshot.run_id, **self._columns(created)))
        return created

    def totals(self) -> RunTotals:
        with self._sessions() as session:
            count, steps, cost, hits, errors = session.execute(
                select(
                    func.count(RunStateRecord.run_id),
                    func.sum(RunStateRecord.trace_steps),
                    func.sum(RunStateRecord.trace_cost_usd),
                    func.sum(RunStateRecord.trace_cache_hits),
                    func.sum(RunStateRecord.trace_errors),
                )
            ).one()
        return RunTotals(count, steps or 0, cost or 0.0, hits or 0, errors or 0)

    def check(self) -> None:
        with self._sessions() as session:
            session.execute(select(RunStateRecord.run_id).limit(1))

    def recent(self, limit: int) -> list[RunData]:
        statement = select(RunStateRecord.payload).order_by(
            RunStateRecord.updated_at.desc(), RunStateRecord.run_id.desc(),
        ).limit(limit)
        with self._sessions() as session:
            return [RunData.model_validate(row) for row in session.scalars(statement)]


def default_run_repository() -> RunRepository:
    url = os.getenv("RUN_DATABASE_URL", "").strip()
    if url:
        return SqlRunRepository(build_session_factory(build_engine(url)))
    return MemoryRunRepository()
