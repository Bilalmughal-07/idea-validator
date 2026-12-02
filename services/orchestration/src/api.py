"""Internal M3 boundary for creating and resuming bounded workflows."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from schemas import (
    ApprovalRequest,
    DiscoverRequest,
    RunKind,
    RunStartedResponse,
    RunStatusResponse,
    ValidateRequest,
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
def discover(request: DiscoverRequest) -> RunStartedResponse:
    return runs.start(RunKind.DISCOVER, request)


@app.post("/validate", status_code=202)
def validate(request: ValidateRequest) -> RunStartedResponse:
    return runs.start(RunKind.VALIDATE, request)


@app.get("/runs/{run_id}")
def get_run(run_id: str) -> RunStatusResponse:
    snapshot = runs.status(run_id)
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
