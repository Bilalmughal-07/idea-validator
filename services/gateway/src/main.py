"""M1 gateway contract skeleton.

This phase provides real run lifecycle behavior and the public contract surface. Auth, persistence,
orchestration and verdict computation are intentionally separate Phase 2/3 tasks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, HTTPException, status

from schemas import (
    DiscoverRequest,
    HealthResponse,
    RunEvent,
    RunEventKind,
    RunKind,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    ValidateRequest,
)
from schemas.version import CONTRACT_VERSION

SERVICE_VERSION = "0.1.0"


@dataclass
class StoredRun:
    started: RunStartedResponse
    events: list[RunEvent] = field(default_factory=list)

    def status(self) -> RunStatus:
        if self.events and self.events[-1].kind == RunEventKind.RUN_FAILED:
            return RunStatus.FAILED
        if self.events and self.events[-1].kind == RunEventKind.RUN_COMPLETED:
            return RunStatus.COMPLETED
        return RunStatus.RUNNING


class InMemoryRunStore:
    """Replaceable boundary for M2 persistence; useful for contract/component tests."""

    def __init__(self) -> None:
        self._runs: dict[str, StoredRun] = {}

    def create(self, kind: RunKind) -> StoredRun:
        started = RunStartedResponse(kind=kind, status=RunStatus.QUEUED)
        run = StoredRun(started=started)
        run.events.append(
            RunEvent(
                sequence=1,
                run_id=started.run_id,
                kind=RunEventKind.RUN_STARTED,
                message=f"{kind.value} run accepted by gateway",
                agent="gateway",
            )
        )
        self._runs[started.run_id] = run
        return run

    def get(self, run_id: str) -> StoredRun | None:
        return self._runs.get(run_id)

    def snapshot(self, run: StoredRun) -> RunStatusResponse:
        return RunStatusResponse(
            run_id=run.started.run_id,
            kind=run.started.kind,
            status=run.status(),
            events=run.events,
        )


store = InMemoryRunStore()
app = FastAPI(title="Idea Validator Gateway", version=SERVICE_VERSION)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(service="gateway", status="ok", version=SERVICE_VERSION)


@app.get("/ready", response_model=HealthResponse)
def ready() -> HealthResponse:
    return HealthResponse(service="gateway", status="ready", version=SERVICE_VERSION)


def _start_run(kind: RunKind, request: Any) -> RunStartedResponse:
    # Model validation occurs before this function. The request is retained only to make the
    # future M2/M3 handoff explicit; no user input is silently discarded by the API contract.
    _ = request
    return store.create(kind).started


@app.post("/discover", response_model=RunStartedResponse, status_code=status.HTTP_202_ACCEPTED)
def discover(request: DiscoverRequest) -> RunStartedResponse:
    return _start_run(RunKind.DISCOVER, request)


@app.post("/validate", response_model=RunStartedResponse, status_code=status.HTTP_202_ACCEPTED)
def validate(request: ValidateRequest) -> RunStartedResponse:
    return _start_run(RunKind.VALIDATE, request)


@app.get("/runs/{run_id}", response_model=RunStatusResponse)
def get_run(run_id: str) -> RunStatusResponse:
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return store.snapshot(run)


@app.get("/runs/{run_id}/events", response_model=list[RunEvent])
def get_run_events(run_id: str) -> list[RunEvent]:
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return run.events


@app.get("/metrics")
def metrics() -> dict[str, int | str]:
    return {
        "service": "gateway",
        "contract_version": CONTRACT_VERSION,
        "runs_created": len(store._runs),
    }
