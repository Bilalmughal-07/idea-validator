"""M1 gateway contract skeleton.

This phase provides real run lifecycle behavior and the public contract surface. Auth, persistence,
orchestration and verdict computation are intentionally separate Phase 2/3 tasks.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from schemas import (
    DiscoverRequest,
    HealthResponse,
    RunEvent,
    RunKind,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    ValidateRequest,
)
from schemas.version import CONTRACT_VERSION
from services.orchestration.src.workflow import (
    StepDefinition,
    StepOutput,
    WorkflowOrchestrator,
    WorkflowRun,
)

SERVICE_VERSION = "0.1.0"


@dataclass
class StoredRun:
    started: RunStartedResponse
    workflow: WorkflowRun

    def status(self) -> RunStatus:
        return self.workflow.status


class InMemoryRunStore:
    """Replaceable boundary for M2 persistence; useful for contract/component tests."""

    def __init__(self) -> None:
        self._runs: dict[str, StoredRun] = {}
        self._orchestrator = WorkflowOrchestrator()

    def create(self, kind: RunKind, request: Any) -> StoredRun:
        workflow = self._orchestrator.start(
            kind,
            {"request": request.model_dump(), "kind": kind.value},
            (
                StepDefinition(
                    "accept_request",
                    _accept_request,
                    input_keys=("request",),
                    estimated_cost_usd=0.0,
                    max_retries=0,
                ),
            ),
            budget_usd=0.0,
        )
        workflow = self._orchestrator.execute(workflow.run_id)
        started = RunStartedResponse(run_id=workflow.run_id, kind=kind, status=RunStatus.QUEUED)
        run = StoredRun(started=started, workflow=workflow)
        self._runs[started.run_id] = run
        return run

    def get(self, run_id: str) -> StoredRun | None:
        return self._runs.get(run_id)

    def snapshot(self, run: StoredRun) -> RunStatusResponse:
        return RunStatusResponse(
            run_id=run.started.run_id,
            kind=run.started.kind,
            status=run.status(),
            events=run.workflow.events,
        )


store = InMemoryRunStore()
app = FastAPI(title="Idea Validator Gateway", version=SERVICE_VERSION)
WEB_ROOT = Path(__file__).resolve().parents[3] / "web"
if WEB_ROOT.exists():
    app.mount("/ui", StaticFiles(directory=WEB_ROOT, html=True), name="ui")


@app.get("/", include_in_schema=False)
def homepage() -> FileResponse:
    return FileResponse(WEB_ROOT / "index.html")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(service="gateway", status="ok", version=SERVICE_VERSION)


@app.get("/ready", response_model=HealthResponse)
def ready() -> HealthResponse:
    return HealthResponse(service="gateway", status="ready", version=SERVICE_VERSION)


def _accept_request(context: Mapping[str, Any]) -> StepOutput:
    """Keep the first gateway step deterministic until downstream agents are wired."""

    return StepOutput({"accepted": True, "kind": context["kind"]})


def _start_run(kind: RunKind, request: Any) -> RunStartedResponse:
    # Model validation occurs before this function; the orchestrator retains the validated input.
    return store.create(kind, request).started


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
    return run.workflow.events


@app.get("/metrics")
def metrics() -> dict[str, int | str]:
    return {
        "service": "gateway",
        "contract_version": CONTRACT_VERSION,
        "runs_created": len(store._runs),
    }
