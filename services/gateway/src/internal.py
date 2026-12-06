"""Typed HTTP clients for deployment-internal module boundaries."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote

import httpx
from pydantic import BaseModel, TypeAdapter, ValidationError

from schemas import (
    ApprovalRequest,
    ChallengeRequest,
    ChallengeResponse,
    ClaimReview,
    ClarificationAnswer,
    DiscoverRequest,
    ObjectionApplication,
    RunKind,
    RunStartedResponse,
    RunStatusResponse,
    TraceRecord,
    ValidateRequest,
    Verdict,
    VerdictRequest,
    WhatIfApplication,
)
from services.profile.src.run_repository import RunTotals

type RunRequest = DiscoverRequest | ValidateRequest


class ApprovalConflict(RuntimeError):
    """The approval checkpoint was already consumed or is no longer waiting."""


class ClarificationConflict(RuntimeError):
    """The run has no pending clarification or an answer was already accepted."""


class RevisionConflict(RuntimeError):
    """This validation version already has a revision or cannot be revised."""


class ChallengeConflict(RuntimeError):
    """A completed score claim changed before its review could be stored."""


class InternalServiceError(RuntimeError):
    """An internal service did not return a usable response."""


class ModuleHttp:
    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("module URL must use http or https")
        self._base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=35.0, trust_env=False)

    def request(
        self,
        method: str,
        path: str,
        payload: BaseModel | None = None,
        *,
        allow_missing: bool = False,
    ) -> Any:
        try:
            response = self._client.request(
                method, self._base_url + path,
                json=payload.model_dump(mode="json") if payload is not None else None,
            )
            if response.status_code == 404 and allow_missing:
                return None
            if response.status_code == 409 and path.endswith("/approve"):
                raise ApprovalConflict
            if response.status_code == 409 and path.endswith("/answer"):
                raise ClarificationConflict
            if response.status_code == 409 and path.endswith("/what-if"):
                raise RevisionConflict
            if response.status_code == 409 and path.endswith("/challenge-review"):
                raise ChallengeConflict
            if response.status_code == 409 and path.endswith("/objection-version"):
                raise ChallengeConflict
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise InternalServiceError("an internal service is unavailable") from exc

    def check(self) -> None:
        self.request("GET", "/ready")


def _run_path(run_id: str) -> str:
    return f"/runs/{quote(run_id, safe='')}"


class OrchestrationClient(ModuleHttp):
    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        super().__init__(base_url, client or httpx.Client(
            timeout=float(os.getenv("ORCHESTRATION_TIMEOUT_SECONDS", "35")),
            trust_env=False,
        ))

    def start(self, kind: RunKind, request: RunRequest) -> RunStartedResponse:
        return RunStartedResponse.model_validate(self.request("POST", f"/{kind.value}", request))

    def status(self, run_id: str) -> RunStatusResponse | None:
        data = self.request("GET", _run_path(run_id), allow_missing=True)
        return RunStatusResponse.model_validate(data) if data is not None else None

    def versions(self, run_id: str) -> list[RunStatusResponse] | None:
        data = self.request("GET", f"{_run_path(run_id)}/versions", allow_missing=True)
        if data is None:
            return None
        return TypeAdapter(list[RunStatusResponse]).validate_python(data)

    def history(self, owner_id: str) -> list[RunStatusResponse]:
        data = self.request("GET", f"/history/{quote(owner_id, safe='')}")
        return TypeAdapter(list[RunStatusResponse]).validate_python(data)

    def record_challenge(self, run_id: str, review: ClaimReview) -> RunStatusResponse | None:
        data = self.request(
            "POST", f"{_run_path(run_id)}/challenge-review", review, allow_missing=True,
        )
        return RunStatusResponse.model_validate(data) if data is not None else None

    def apply_objection(
        self, run_id: str, application: ObjectionApplication
    ) -> RunStatusResponse | None:
        data = self.request(
            "POST", f"{_run_path(run_id)}/objection-version", application, allow_missing=True,
        )
        return RunStatusResponse.model_validate(data) if data is not None else None

    def approve(self, run_id: str, approval: ApprovalRequest) -> RunStatusResponse | None:
        data = self.request("POST", f"{_run_path(run_id)}/approve", approval, allow_missing=True)
        return RunStatusResponse.model_validate(data) if data is not None else None

    def answer(self, run_id: str, answer: ClarificationAnswer) -> RunStatusResponse | None:
        data = self.request("POST", f"{_run_path(run_id)}/answer", answer, allow_missing=True)
        return RunStatusResponse.model_validate(data) if data is not None else None

    def apply_what_if(
        self, run_id: str, application: WhatIfApplication
    ) -> RunStartedResponse | None:
        data = self.request("POST", f"{_run_path(run_id)}/what-if", application, allow_missing=True)
        return RunStartedResponse.model_validate(data) if data is not None else None


class AgentOpsClient(ModuleHttp):
    def trace(self, run_id: str) -> tuple[TraceRecord, ...] | None:
        data = self.request("GET", f"{_run_path(run_id)}/trace", allow_missing=True)
        if data is None:
            return None
        return TypeAdapter(tuple[TraceRecord, ...]).validate_python(data)

    def totals(self) -> RunTotals:
        return TypeAdapter(RunTotals).validate_python(self.request("GET", "/totals"))

    def overview(self) -> dict[str, Any]:
        return TypeAdapter(dict[str, Any]).validate_python(self.request("GET", "/overview"))


class DebateRequest(BaseModel):
    idea_id: str
    statement: str
    evidence_ids: list[str]
    evidence: dict[str, str]


class DebateResult(BaseModel):
    status: str
    rounds: int
    reason: str
    replay_digest: str


class AgentsClient(ModuleHttp):
    def debate(self, payload: DebateRequest) -> DebateResult:
        return DebateResult.model_validate(self.request("POST", "/debate", payload))


class GuardrailsClient(ModuleHttp):
    def check_input(self, payload: BaseModel) -> dict[str, Any]:
        return TypeAdapter(dict[str, Any]).validate_python(
            self.request("POST", "/input/check", payload),
        )

    def metrics(self) -> dict[str, int]:
        return TypeAdapter(dict[str, int]).validate_python(self.request("GET", "/metrics"))

    def challenge(self, request: ChallengeRequest) -> ChallengeResponse:
        return ChallengeResponse.model_validate(self.request("POST", "/challenge", request))


class VerdictClient(ModuleHttp):
    def evaluate(self, request: VerdictRequest) -> Verdict:
        try:
            verdict = Verdict.model_validate(self.request("POST", "/verdict", request))
        except ValidationError as exc:
            raise InternalServiceError("verdict service returned invalid data") from exc
        if (verdict.run_id, verdict.idea_id, verdict.version) != (
            request.run_id, request.idea_id, request.version
        ):
            raise InternalServiceError("verdict service returned a different run or idea")
        return verdict
