"""Internal M3 boundary for creating and resuming bounded workflows."""

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from schemas import (
    ApprovalRequest,
    ClaimReview,
    ClarificationAnswer,
    DiscoverRequest,
    ObjectionApplication,
    RunKind,
    RunStartedResponse,
    RunStatusResponse,
    ValidateRequest,
    WhatIfApplication,
)
from services.gateway.src.internal import (
    ChallengeConflict,
    ClarificationConflict,
    RevisionConflict,
    RunRequest,
)
from services.gateway.src.runs import ApprovalConflict, default_run_lifecycle

app = FastAPI(title="Idea Validator Orchestration", version="m3@v1")
runs = default_run_lifecycle()


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "orchestration", "status": "ok", "version": "m3@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    runs.check()
    return {"service": "orchestration", "status": "ready", "version": "m3@v1"}


@app.exception_handler(SQLAlchemyError)
def run_database_unavailable(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "run storage is unavailable"})


@app.post("/discover", status_code=202)
def discover(request: DiscoverRequest, tasks: BackgroundTasks) -> RunStartedResponse:
    return _start(RunKind.DISCOVER, request, tasks)


@app.post("/validate", status_code=202)
def validate(request: ValidateRequest, tasks: BackgroundTasks) -> RunStartedResponse:
    return _start(RunKind.VALIDATE, request, tasks)


def _start(kind: RunKind, request: RunRequest, tasks: BackgroundTasks) -> RunStartedResponse:
    if request.live_events:
        started = runs.enqueue(kind, request)
        tasks.add_task(runs.execute_queued, started.run_id)
        return started
    return runs.start(kind, request)


@app.get("/runs/{run_id}")
def get_run(run_id: str) -> RunStatusResponse:
    snapshot = runs.status(run_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="run not found")
    return snapshot


@app.get("/runs/{run_id}/versions")
def get_versions(run_id: str) -> list[RunStatusResponse]:
    versions = runs.versions(run_id)
    if versions is None:
        raise HTTPException(status_code=404, detail="run not found")
    return versions


@app.get("/history/{owner_id}")
def get_history(owner_id: str) -> list[RunStatusResponse]:
    return runs.history(owner_id)


@app.post("/runs/{run_id}/challenge-review")
def record_challenge(run_id: str, review: ClaimReview) -> RunStatusResponse:
    try:
        snapshot = runs.record_challenge(run_id, review)
    except ChallengeConflict as exc:
        raise HTTPException(status_code=409, detail="claim changed before review") from exc
    if snapshot is None:
        raise HTTPException(status_code=404, detail="run not found")
    return snapshot


@app.post("/runs/{run_id}/objection-version")
def apply_objection(run_id: str, application: ObjectionApplication) -> RunStatusResponse:
    try:
        snapshot = runs.apply_objection(run_id, application)
    except ChallengeConflict as exc:
        raise HTTPException(status_code=409, detail="objection cannot revise this run") from exc
    if snapshot is None:
        raise HTTPException(status_code=404, detail="run not found")
    return snapshot


@app.post("/runs/{run_id}/approve")
def approve(run_id: str, request: ApprovalRequest) -> RunStatusResponse:
    try:
        snapshot = runs.approve(run_id, request)
    except ApprovalConflict as exc:
        raise HTTPException(status_code=409, detail="run is not waiting for approval") from exc
    if snapshot is None:
        raise HTTPException(status_code=404, detail="run not found")
    return snapshot


@app.post("/runs/{run_id}/answer")
def answer(run_id: str, request: ClarificationAnswer) -> RunStatusResponse:
    try:
        snapshot = runs.answer(run_id, request)
    except ClarificationConflict as exc:
        raise HTTPException(status_code=409, detail="run is not waiting for an answer") from exc
    if snapshot is None:
        raise HTTPException(status_code=404, detail="run not found")
    return snapshot


@app.post("/runs/{run_id}/what-if", status_code=202)
def apply_what_if(
    run_id: str, request: WhatIfApplication, tasks: BackgroundTasks
) -> RunStartedResponse:
    try:
        started = runs.apply_what_if(run_id, request)
    except RevisionConflict as exc:
        raise HTTPException(status_code=409, detail="version cannot be revised") from exc
    if started is None:
        raise HTTPException(status_code=404, detail="run not found")
    tasks.add_task(runs.execute_queued, started.run_id)
    return started
