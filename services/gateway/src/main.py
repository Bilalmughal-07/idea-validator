"""Public gateway for bounded, evidence-backed Discover and Validate runs."""

from __future__ import annotations

from _thread import LockType
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from schemas import (
    ApprovalRequest,
    DiscoverRequest,
    HealthResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RunEvent,
    RunEventKind,
    RunKind,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    StudentProfile,
    TokenResponse,
    ValidateRequest,
)
from schemas.version import CONTRACT_VERSION
from services.agentops.src.tracing import TraceMetrics, TraceRecorder
from services.gateway.src.pipeline import GatewayPipeline
from services.gateway.src.profile import (
    ProfileClient,
    ProfileGatewayError,
    default_profile_client,
)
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
    trace: TraceRecorder
    result: Any | None = None
    decision_lock: LockType = field(default_factory=Lock, repr=False, compare=False)

    def status(self) -> RunStatus:
        return self.workflow.status


class InMemoryRunStore:
    """Replaceable boundary for M2 persistence; useful for contract/component tests."""

    def __init__(self, pipeline: GatewayPipeline | None = None) -> None:
        self._runs: dict[str, StoredRun] = {}
        self._orchestrator = WorkflowOrchestrator()
        self._pipeline = pipeline or GatewayPipeline()

    def create(self, kind: RunKind, request: Any) -> StoredRun:
        started = RunStartedResponse(run_id=f"run_{uuid4().hex[:12]}", kind=kind)
        trace = TraceRecorder(started.run_id)

        def run_pipeline(context: Mapping[str, Any]) -> StepOutput:
            del context
            result = self._pipeline.execute(kind, request, run_id=started.run_id, trace=trace)
            return StepOutput(result)

        workflow = self._orchestrator.start(
            kind,
            {"request": request, "kind": kind.value},
            (
                StepDefinition(
                    "accept_request",
                    _accept_request,
                    input_keys=("request",),
                    estimated_cost_usd=0.0,
                    max_retries=0,
                ),
                StepDefinition(
                    "run_pipeline",
                    run_pipeline,
                    input_keys=("request", "kind"),
                    depends_on=("accept_request",),
                    estimated_cost_usd=0.05 if getattr(request, "deep_search", False) else 0.0,
                    max_retries=0,
                ),
            ),
            budget_usd=0.0,
            run_id=started.run_id,
        )
        workflow = self._orchestrator.execute(workflow.run_id)
        pipeline_record = workflow.records["run_pipeline"]
        result = pipeline_record.output if pipeline_record.status.value == "completed" else None
        run = StoredRun(started=started, workflow=workflow, trace=trace, result=result)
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
            verdict=run.result.verdict if run.result is not None else None,
            result=run.result,
            spent_usd=run.workflow.spent_usd,
            pending_cost_usd=run.workflow.pending_cost_usd,
        )


store = InMemoryRunStore()
profile_client: ProfileClient = default_profile_client()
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


def _accept_request(context: Mapping[str, Any]) -> StepOutput:
    """Keep the first gateway step deterministic until downstream agents are wired."""

    return StepOutput({"accepted": True, "kind": context["kind"]})


def _start_run(kind: RunKind, request: Any) -> RunStartedResponse:
    # Model validation occurs before this function; the orchestrator retains the validated input.
    run = store.create(kind, request)
    return run.started.model_copy(update={"status": run.workflow.status})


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
def get_run_events(run_id: str, request: Request) -> list[RunEvent] | StreamingResponse:
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    if "text/event-stream" in request.headers.get("accept", ""):
        return StreamingResponse(
            _event_stream(run.workflow.events),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    return run.workflow.events


def _event_stream(events: list[RunEvent]) -> Iterator[str]:
    for event in events:
        payload = event.model_dump_json()
        yield f"event: run_event\ndata: {payload}\n\n"
    yield "event: end\ndata: {}\n\n"


@app.get("/runs/{run_id}/trace")
def get_run_trace(run_id: str) -> list[dict[str, Any]]:
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return [record.model_dump(mode="json") for record in run.trace.records]


@app.post("/runs/{run_id}/approve", response_model=RunStatusResponse)
def approve_run(run_id: str, request: ApprovalRequest) -> RunStatusResponse:
    """Resume a budget-paused deep search only after an explicit user decision."""

    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    with run.decision_lock:
        if run.status() != RunStatus.WAITING_FOR_APPROVAL:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="run is not waiting for approval"
            )
        if request.decision.value == "decline":
            run.workflow.pending_cost_usd = 0.0
            run.workflow.status = RunStatus.CANCELLED
            run.workflow.emit(
                RunEventKind.RUN_CANCELLED,
                "deep-search approval was declined; no chargeable step was run",
                agent="gateway",
            )
        else:
            run.workflow = store._orchestrator.execute(run_id, approved=True)
            if run.workflow.records["run_pipeline"].status.value == "completed":
                run.result = run.workflow.records["run_pipeline"].output
        return store.snapshot(run)


@app.get("/metrics")
def metrics() -> dict[str, int | float | str]:
    trace_metrics = _aggregate_trace_metrics(store._runs.values())
    return {
        "service": "gateway",
        "contract_version": CONTRACT_VERSION,
        "runs_created": len(store._runs),
        "trace_steps": trace_metrics.steps,
        "trace_cost_usd": trace_metrics.cost_usd,
        "trace_cache_hits": trace_metrics.cache_hits,
        "trace_errors": trace_metrics.errors,
    }


def _aggregate_trace_metrics(runs: Iterable[StoredRun]) -> TraceMetrics:
    records = [record for run in runs for record in run.trace.records]
    return TraceMetrics(
        steps=len(records),
        tokens=sum(record.tokens_in + record.tokens_out for record in records),
        cost_usd=round(sum(record.cost_usd for record in records), 8),
        cache_hits=sum(record.cache_hit for record in records),
        errors=sum(record.error is not None for record in records),
        retries=sum(record.retries for record in records),
    )
