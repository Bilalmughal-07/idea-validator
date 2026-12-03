"""Public gateway for bounded, evidence-backed Discover and Validate runs."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from schemas import (
    ApprovalRequest,
    DiscoverRequest,
    HealthResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RunEvent,
    RunKind,
    RunStartedResponse,
    RunStatusResponse,
    StudentProfile,
    TokenResponse,
    ValidateRequest,
)
from schemas.version import CONTRACT_VERSION
from services.gateway.src.internal import AgentOpsClient, InternalServiceError, OrchestrationClient
from services.gateway.src.profile import (
    ProfileClient,
    ProfileGatewayError,
    default_profile_client,
)
from services.gateway.src.runs import ApprovalConflict, RunLifecycle, default_run_lifecycle

SERVICE_VERSION = "0.1.0"


_local_runs = default_run_lifecycle()
_orchestration_url = os.getenv("ORCHESTRATION_URL", "").strip()
_agentops_url = os.getenv("AGENTOPS_URL", "").strip()
runs: RunLifecycle | OrchestrationClient = (
    OrchestrationClient(_orchestration_url) if _orchestration_url else _local_runs
)
observability: RunLifecycle | AgentOpsClient = (
    AgentOpsClient(_agentops_url) if _agentops_url else _local_runs
)
profile_client: ProfileClient = default_profile_client()
app = FastAPI(title="Idea Validator Gateway", version=SERVICE_VERSION)
WEB_ROOT = Path(__file__).resolve().parents[3] / "web"
if WEB_ROOT.exists():
    app.mount("/ui", StaticFiles(directory=WEB_ROOT, html=True), name="ui")


@app.get("/", include_in_schema=False)
def homepage() -> RedirectResponse:
    return RedirectResponse("/ui/")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(service="gateway", status="ok", version=SERVICE_VERSION)


@app.get("/ready", response_model=HealthResponse)
def ready() -> HealthResponse:
    runs.check()
    if observability is not runs:
        observability.check()
    return HealthResponse(service="gateway", status="ready", version=SERVICE_VERSION)


@app.exception_handler(SQLAlchemyError)
@app.exception_handler(InternalServiceError)
@app.exception_handler(ValidationError)
def run_dependency_unavailable(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "run service is unavailable"})


def _profile_error(exc: ProfileGatewayError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=str(exc))


@app.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest) -> TokenResponse:
    try:
        return profile_client.register(request)
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc


@app.post("/auth/login", response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    try:
        return profile_client.login(request)
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc


def _bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="authentication required",
        )
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="authentication required",
        )
    return token


@app.get("/profile", response_model=StudentProfile)
def get_profile(authorization: str | None = Header(default=None)) -> StudentProfile:
    try:
        return profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc


@app.put("/profile", response_model=StudentProfile)
def update_profile(
    request: ProfileUpdateRequest,
    authorization: str | None = Header(default=None),
) -> StudentProfile:
    try:
        return profile_client.update_profile(_bearer_token(authorization), request)
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc


@app.post("/discover", response_model=RunStartedResponse, status_code=status.HTTP_202_ACCEPTED)
def discover(request: DiscoverRequest) -> RunStartedResponse:
    return runs.start(RunKind.DISCOVER, request)


@app.post("/validate", response_model=RunStartedResponse, status_code=status.HTTP_202_ACCEPTED)
def validate(request: ValidateRequest) -> RunStartedResponse:
    return runs.start(RunKind.VALIDATE, request)


@app.get("/runs/{run_id}", response_model=RunStatusResponse)
def get_run(run_id: str) -> RunStatusResponse:
    run = runs.status(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return run


@app.get("/runs/{run_id}/events", response_model=list[RunEvent])
def get_run_events(run_id: str, request: Request) -> list[RunEvent] | StreamingResponse:
    run = get_run(run_id)
    if "text/event-stream" in request.headers.get("accept", ""):
        return StreamingResponse(
            _event_stream(run.events),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    return run.events


def _event_stream(events: list[RunEvent]) -> Iterator[str]:
    for event in events:
        payload = event.model_dump_json()
        yield f"event: run_event\ndata: {payload}\n\n"
    yield "event: end\ndata: {}\n\n"


@app.get("/runs/{run_id}/trace")
def get_run_trace(run_id: str) -> list[dict[str, Any]]:
    trace = observability.trace(run_id)
    if trace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return [record.model_dump(mode="json") for record in trace]


@app.post("/runs/{run_id}/approve", response_model=RunStatusResponse)
def approve_run(run_id: str, request: ApprovalRequest) -> RunStatusResponse:
    """Resume a budget-paused deep search only after an explicit user decision."""

    try:
        snapshot = runs.approve(run_id, request)
    except ApprovalConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="run is not waiting for approval"
        ) from exc
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return snapshot


@app.get("/metrics")
def metrics() -> dict[str, int | float | str]:
    totals = observability.totals()
    return {
        "service": "gateway",
        "contract_version": CONTRACT_VERSION,
        "runs_created": totals.runs_created,
        "trace_steps": totals.trace_steps,
        "trace_cost_usd": round(totals.trace_cost_usd, 8),
        "trace_cache_hits": totals.trace_cache_hits,
        "trace_errors": totals.trace_errors,
    }
