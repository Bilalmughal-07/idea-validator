"""Public gateway for bounded, evidence-backed Discover and Validate runs."""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from time import monotonic
from typing import Any

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.base import RequestResponseEndpoint

from schemas import (
    ApprovalRequest,
    ChallengeRequest,
    ChallengeResponse,
    ClaimReview,
    ClarificationAnswer,
    DimensionName,
    DiscoverRequest,
    HealthResponse,
    IdeaComparison,
    LoginRequest,
    ObjectionApplication,
    ProfileUpdateRequest,
    RegisterRequest,
    RunEvent,
    RunKind,
    RunStartedResponse,
    RunStatus,
    RunStatusResponse,
    StudentProfile,
    TokenResponse,
    ValidateRequest,
    WhatIfApplication,
)
from schemas.version import CONTRACT_VERSION
from services.gateway.src.internal import (
    AgentOpsClient,
    ChallengeConflict,
    ClarificationConflict,
    GuardrailsClient,
    InternalServiceError,
    OrchestrationClient,
    RevisionConflict,
    RunRequest,
)
from services.gateway.src.profile import (
    ProfileClient,
    ProfileGatewayError,
    default_profile_client,
)
from services.gateway.src.rate_limit import WriteRateLimit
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
_guardrails_url = os.getenv("GUARDRAILS_URL", "").strip()
guardrails: GuardrailsClient | None = GuardrailsClient(_guardrails_url) if _guardrails_url else None
app = FastAPI(title="Idea Validator Gateway", version=SERVICE_VERSION)
write_rate_limit = WriteRateLimit(
    auth_limit=int(os.getenv("GATEWAY_AUTH_REQUEST_LIMIT", "12")),
    write_limit=int(os.getenv("GATEWAY_WRITE_REQUEST_LIMIT", "30")),
    window_seconds=int(os.getenv("GATEWAY_RATE_WINDOW_SECONDS", "60")),
)


@app.middleware("http")
async def limit_public_writes(request: Request, call_next: RequestResponseEndpoint) -> Response:
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        peer = request.client.host if request.client else "unknown"
        retry_after = write_rate_limit.retry_after(peer, auth=request.url.path.startswith("/auth/"))
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                content={"detail": "gateway rate limit reached"},
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)


@app.get("/ui/runtime-config.js", include_in_schema=False)
def runtime_ui_config() -> Response:
    prefix = os.getenv("PUBLIC_API_PREFIX", "").rstrip("/")
    if prefix and not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+", prefix):
        prefix = ""
    return Response(
        f"globalThis.ideaValidatorConfig = {json.dumps({'apiPrefix': prefix})};",
        media_type="text/javascript",
        headers={"Cache-Control": "no-store"},
    )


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
def discover(
    request: DiscoverRequest, tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
) -> RunStartedResponse:
    owner_id = _authenticated_owner(authorization, request.profile.user_id)
    request = request.model_copy(update={"owner_id": owner_id})
    return _start(RunKind.DISCOVER, request, tasks)


@app.post("/validate", response_model=RunStartedResponse, status_code=status.HTTP_202_ACCEPTED)
def validate(
    request: ValidateRequest, tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
) -> RunStartedResponse:
    owner_id = _authenticated_owner(authorization, request.profile.user_id)
    request = request.model_copy(
        update={"owner_id": owner_id, "version": 1, "idea_card_id": None}
    )
    return _start(RunKind.VALIDATE, request, tasks)


def _authenticated_owner(authorization: str | None, profile_user_id: str) -> str | None:
    if not authorization:
        return None
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    if owner.user_id != profile_user_id:
        raise HTTPException(status_code=403, detail="profile does not belong to the user")
    return owner.user_id


def _start(kind: RunKind, request: RunRequest, tasks: BackgroundTasks) -> RunStartedResponse:
    details = (
        (request.idea, request.risk_blocker, request.duplicate_product)
        if isinstance(request, ValidateRequest) else (request.niche,)
    )
    for raw_text in details:
        if raw_text:
            _check_user_text(raw_text)
    if request.live_events and isinstance(runs, RunLifecycle):
        started = runs.enqueue(kind, request)
        tasks.add_task(runs.execute_queued, started.run_id)
        return started
    return runs.start(kind, request)


def _check_user_text(raw_text: str) -> None:
    from services.guardrails.src.api import InputCheckRequest, check_input

    check = InputCheckRequest(text=raw_text)
    accepted = check_input(check).accepted if guardrails is None else (
        guardrails.check_input(check).get("accepted") is True
    )
    if not accepted:
        raise HTTPException(status_code=422, detail="The text was blocked by the input guardrail")


@app.get("/runs/{run_id}", response_model=RunStatusResponse)
def get_run(run_id: str) -> RunStatusResponse:
    run = runs.status(run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return run


@app.get("/runs/{run_id}/versions", response_model=list[RunStatusResponse])
def get_versions(
    run_id: str, authorization: str | None = Header(default=None)
) -> list[RunStatusResponse]:
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    current = get_run(run_id)
    if current.owner_id is None or current.owner_id != owner.user_id:
        raise HTTPException(status_code=403, detail="run does not belong to the user")
    versions = runs.versions(run_id)
    if versions is None:
        raise HTTPException(status_code=404, detail="run not found")
    return versions


@app.get("/history", response_model=list[RunStatusResponse])
def history(authorization: str | None = Header(default=None)) -> list[RunStatusResponse]:
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    return runs.history(owner.user_id)


@app.get("/compare", response_model=IdeaComparison)
def compare(
    left: str, right: str, authorization: str | None = Header(default=None)
) -> IdeaComparison:
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    left_run, right_run = get_run(left), get_run(right)
    if (
        left_run.owner_id != owner.user_id or right_run.owner_id != owner.user_id
    ):
        raise HTTPException(status_code=403, detail="ideas do not belong to the user")
    try:
        return IdeaComparison(left=left_run, right=right_run)
    except ValidationError as exc:
        raise HTTPException(status_code=409, detail="select two different scored ideas") from exc


class RunChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idea_id: str = Field(min_length=1, max_length=128)
    dimension: DimensionName
    objection: str | None = Field(default=None, min_length=3, max_length=5_000)

    @field_validator("objection")
    @classmethod
    def objection_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("objection must not be blank")
        return value


class RunChallengeResponse(ChallengeResponse):
    revised_run_id: str | None = None


@app.post("/runs/{run_id}/challenge", response_model=RunChallengeResponse)
def challenge_run(
    run_id: str, request: RunChallengeRequest,
    authorization: str | None = Header(default=None),
) -> RunChallengeResponse:
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    run = get_run(run_id)
    if run.owner_id is None or run.owner_id != owner.user_id:
        raise HTTPException(status_code=403, detail="run does not belong to the user")
    if run.status != RunStatus.COMPLETED or run.verdict is None or run.result is None:
        raise HTTPException(status_code=409, detail="run has no completed verdict to challenge")
    verdict = run.verdict if run.verdict.idea_id == request.idea_id else next(
        (
            candidate.verdict_details for candidate in run.result.candidates
            if candidate.idea_id == request.idea_id
        ),
        None,
    )
    if verdict is None:
        raise HTTPException(status_code=404, detail="scored idea not found in run")
    score = next(item for item in verdict.scores if item.dimension == request.dimension)
    cited = set(score.evidence_ids)
    evidence = {
        item.evidence_id: item.quote for item in run.result.evidence
        if item.evidence_id in cited
    }
    payload = ChallengeRequest(
        dimension=request.dimension,
        claim=request.objection or score.reason,
        evidence=evidence,
        evidence_ids=score.evidence_ids,
    )
    if guardrails is None:
        from services.guardrails.src.api import challenge as local_challenge

        outcome = local_challenge(payload)
    else:
        outcome = guardrails.challenge(payload)
    if (
        outcome.claim != payload.claim or outcome.dimension != request.dimension
        or list(outcome.evidence_ids) != score.evidence_ids
    ):
        raise HTTPException(
            status_code=503, detail="claim review service returned inconsistent data"
        )
    action = ("remove" if outcome.accepted else "keep") if request.objection else outcome.action
    review = ClaimReview(
        idea_id=verdict.idea_id,
        dimension=request.dimension,
        claim=score.reason,
        action=action,
        reason=outcome.reason,
        evidence_ids=list(outcome.evidence_ids),
    )
    try:
        if request.objection and outcome.accepted:
            if outcome.adjustment is None:
                raise HTTPException(status_code=503, detail="accepted objection has no adjustment")
            saved = runs.apply_objection(
                run_id, ObjectionApplication(review=review, adjustment=outcome.adjustment)
            )
        else:
            saved = runs.record_challenge(run_id, review)
    except ChallengeConflict as exc:
        raise HTTPException(status_code=409, detail="claim changed before review") from exc
    if saved is None:
        raise HTTPException(status_code=404, detail="run not found")
    return RunChallengeResponse(
        **outcome.model_dump(exclude={"action"}),
        action=action,
        revised_run_id=saved.run_id if saved.run_id != run_id else None,
    )


@app.get("/runs/{run_id}/events", response_model=list[RunEvent])
def get_run_events(
    run_id: str, request: Request, follow: bool = False
) -> list[RunEvent] | StreamingResponse:
    run = get_run(run_id)
    if "text/event-stream" in request.headers.get("accept", ""):
        last_id = request.headers.get("last-event-id", "0")
        cursor = (
            int(last_id) if last_id.isascii() and last_id.isdigit() and len(last_id) < 12 else 0
        )
        return StreamingResponse(
            _live_events(run, cursor) if follow else _event_stream(run.events, cursor),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    return run.events


def _event_stream(events: list[RunEvent], cursor: int) -> Iterator[str]:
    for event in events:
        if event.sequence > cursor:
            yield _event_frame(event)
    yield "event: end\ndata: {}\n\n"


def _event_frame(event: RunEvent) -> str:
    return f"id: {event.sequence}\nevent: run_event\ndata: {event.model_dump_json()}\n\n"


async def _live_events(initial: RunStatusResponse, cursor: int) -> AsyncIterator[str]:
    current: RunStatusResponse | None = initial
    previous_state: str | None = None
    started = heartbeat = monotonic()
    yield "retry: 1000\n\n"
    while current is not None:
        for event in current.events:
            if event.sequence > cursor:
                yield _event_frame(event)
                cursor = event.sequence
        state = current.model_dump_json(
            include={"status", "spent_usd", "pending_cost_usd", "clarification_question"}
        )
        if state != previous_state:
            yield f"event: run_state\ndata: {state}\n\n"
            previous_state = state
        if current.status in {RunStatus.COMPLETED, RunStatus.CANCELLED, RunStatus.FAILED}:
            yield "event: end\ndata: {}\n\n"
            return
        now = monotonic()
        if now - started >= 25:
            return  # EventSource reconnects using the last event ID.
        if now - heartbeat >= 10:
            yield ": keep-alive\n\n"
            heartbeat = now
        waiting = current.status in {RunStatus.WAITING_FOR_APPROVAL, RunStatus.WAITING_FOR_ANSWER}
        await asyncio.sleep(1 if waiting else 0.25)
        try:
            current = await asyncio.to_thread(runs.status, initial.run_id)
        except (InternalServiceError, SQLAlchemyError, ValidationError):
            return  # Retry with a fresh snapshot on reconnection.


@app.get("/runs/{run_id}/trace")
def get_run_trace(
    run_id: str, authorization: str | None = Header(default=None),
) -> list[dict[str, Any]]:
    run = get_run(run_id)
    if run.owner_id is not None and _authenticated_owner(authorization, run.owner_id) is None:
        raise HTTPException(status_code=401, detail="authentication required")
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


@app.post("/runs/{run_id}/answer", response_model=RunStatusResponse)
def answer_run(run_id: str, request: ClarificationAnswer) -> RunStatusResponse:
    try:
        snapshot = runs.answer(run_id, request)
    except ClarificationConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="run is not waiting for an answer"
        ) from exc
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="run not found")
    return snapshot


@app.post("/runs/{run_id}/what-if", response_model=RunStartedResponse, status_code=202)
def apply_what_if(
    run_id: str, application: WhatIfApplication, tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
) -> RunStartedResponse:
    try:
        owner = profile_client.get_profile(_bearer_token(authorization))
    except ProfileGatewayError as exc:
        raise _profile_error(exc) from exc
    current = get_run(run_id)
    if current.owner_id is None or current.owner_id != owner.user_id:
        raise HTTPException(status_code=403, detail="run does not belong to the user")
    _check_user_text(application.revised_idea)
    try:
        started = runs.apply_what_if(run_id, application)
    except RevisionConflict as exc:
        raise HTTPException(status_code=409, detail="version cannot be revised") from exc
    if started is None:
        raise HTTPException(status_code=404, detail="run not found")
    if isinstance(runs, RunLifecycle):
        tasks.add_task(runs.execute_queued, started.run_id)
    return started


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


@app.get("/ops/overview")
def ops_overview() -> dict[str, Any]:
    from services.guardrails.src.api import metrics as local_guardrail_metrics

    data = observability.overview()
    try:
        guardrail_counts = (
            guardrails.metrics() if guardrails is not None else local_guardrail_metrics()
        )
        data["blocked_injections"] = guardrail_counts.get("blocked_injections")
    except InternalServiceError:
        data["blocked_injections"] = None
    return data
