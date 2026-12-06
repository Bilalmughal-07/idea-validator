"""M10 model backend routing with an explicit deterministic fallback."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from schemas import DimensionName

from .local_model import LocalFineTunedBackend, LocalScorerError
from .scorer import ParallelScoringService, ScoringRequest, ScoringResponse


class ScoringBackend(Protocol):
    name: str

    def score(self, request: ScoringRequest) -> ScoringResponse:
        """Return schema-valid scores or raise when the backend is unavailable."""


class RemoteScorerError(RuntimeError):
    """The configured M10 scorer cannot safely provide a usable response."""


class RemoteScorerBackend:
    """HTTP adapter for an optional separately served M10 model.

    The adapter uses the existing `/score` request/response contract. It never treats an HTTP 200
    alone as success: the model response must parse and account for all six dimensions before the
    router may use it.
    """

    name = "m10-remote"

    def __init__(
        self, base_url: str, *, timeout_seconds: float = 5.0, bearer_token: str = "",
    ) -> None:
        normalized = base_url.rstrip("/")
        if not normalized.startswith(("http://", "https://")):
            raise ValueError("M10_SCORER_URL must use http or https")
        if timeout_seconds <= 0:
            raise ValueError("M10_SCORER_TIMEOUT_SECONDS must be greater than zero")
        self.base_url = normalized
        self.timeout_seconds = timeout_seconds
        self.bearer_token = bearer_token

    def score(self, request: ScoringRequest) -> ScoringResponse:
        payload = request.model_dump(mode="json")
        headers = {"content-type": "application/json", "accept": "application/json"}
        if self.bearer_token:
            headers["authorization"] = f"Bearer {self.bearer_token}"
        outbound = Request(
            f"{self.base_url}/score",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(outbound, timeout=self.timeout_seconds) as response:  # noqa: S310
                body = json.loads(response.read().decode("utf-8"))
            parsed = ScoringResponse.model_validate(body)
        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
            ValueError,
            json.JSONDecodeError,
        ) as exc:
            raise RemoteScorerError(
                "remote M10 scorer is unavailable or returned invalid JSON"
            ) from exc

        if parsed.idea_id != request.idea_id or parsed.run_id != request.run_id:
            raise RemoteScorerError("remote M10 scorer response does not match the request")
        _validate_dimension_coverage(parsed)
        evidence_ids = {item.evidence_id for item in request.evidence}
        if any(not evidence_ids.issuperset(score.evidence_ids) for score in parsed.scores):
            raise RemoteScorerError("remote M10 scorer cited evidence outside the request")
        return parsed


@dataclass(frozen=True)
class BackendResult:
    response: ScoringResponse
    backend: str
    fallback_used: bool
    fallback_reason: str | None = None


class BaselineBackend:
    name = "deterministic-baseline@m9"

    def __init__(self, service: ParallelScoringService | None = None) -> None:
        self._service = service or ParallelScoringService()

    def score(self, request: ScoringRequest) -> ScoringResponse:
        return self._service.score(request)


class ModelRouter:
    """Use the configured primary scorer, then fail closed to the baseline backend."""

    def __init__(
        self,
        *,
        primary: ScoringBackend | None = None,
        hosted: ScoringBackend | None = None,
        fallback: ScoringBackend | None = None,
        primary_configuration_error: str | None = None,
    ) -> None:
        self.primary = primary
        self.hosted = hosted
        self.fallback = fallback or BaselineBackend()
        self.primary_configuration_error = primary_configuration_error

    @classmethod
    def from_environment(cls) -> ModelRouter:
        raw_url = os.getenv("M10_SCORER_URL", "").strip()
        hosted_url = os.getenv("M10_HOSTED_SCORER_URL", "").strip()
        hosted_token = os.getenv("M10_HOSTED_SCORER_TOKEN", "").strip()
        if not hosted_url and hosted_token and os.getenv("M10_M5_FALLBACK") == "1":
            hosted_url = "http://tool-gateway:8000"
        hosted: ScoringBackend | None = None
        hosted_error: str | None = None
        if hosted_url:
            try:
                hosted = RemoteScorerBackend(
                    hosted_url,
                    timeout_seconds=float(os.getenv("M10_HOSTED_SCORER_TIMEOUT_SECONDS", "20")),
                    bearer_token=hosted_token,
                )
            except ValueError as exc:
                hosted_error = str(exc)
        if not raw_url:
            model_path = os.getenv("M10_MODEL_PATH", "").strip()
            if not model_path:
                return cls(hosted=hosted, primary_configuration_error=hosted_error)
            try:
                primary = LocalFineTunedBackend(
                    model_path,
                    base_model=os.getenv(
                        "M10_BASE_MODEL", "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
                    ),
                    max_new_tokens=int(os.getenv("M10_MAX_NEW_TOKENS", "128")),
                )
                return cls(primary=primary, hosted=hosted)
            except (LocalScorerError, OSError, ValueError, RuntimeError) as exc:
                return cls(
                    hosted=hosted,
                    primary_configuration_error=str(exc),
                )
        try:
            timeout_seconds = float(os.getenv("M10_SCORER_TIMEOUT_SECONDS", "5"))
            return cls(
                primary=RemoteScorerBackend(raw_url, timeout_seconds=timeout_seconds),
                hosted=hosted,
            )
        except ValueError as exc:
            return cls(hosted=hosted, primary_configuration_error=str(exc))

    def model_status(self) -> dict[str, str | bool]:
        """Describe primary-model availability without overstating baseline readiness."""

        if self.primary is not None:
            return {
                "primary_configured": True,
                "primary_backend": self.primary.name,
                "hosted_configured": self.hosted is not None,
                "fallback_backend": self.fallback.name,
                "mode": (
                    "local_primary_with_fail_closed_fallback"
                    if isinstance(self.primary, LocalFineTunedBackend)
                    else "remote_primary_with_fail_closed_fallback"
                ),
            }
        return {
            "primary_configured": False,
            "primary_backend": "unconfigured",
            "hosted_configured": self.hosted is not None,
            "fallback_backend": self.fallback.name,
            "mode": "hosted_then_baseline" if self.hosted else "baseline_fallback_only",
            "primary_configuration_error": self.primary_configuration_error or "not configured",
        }

    def score(self, request: ScoringRequest) -> BackendResult:
        if self.primary is None:
            if self.hosted is not None:
                try:
                    response = self.hosted.score(request)
                    return BackendResult(
                        response=response.model_copy(
                            update={
                                "fallback_used": True,
                                "fallback_reason": "primary scorer is unavailable",
                            }
                        ),
                        backend=self.hosted.name,
                        fallback_used=True,
                        fallback_reason="primary scorer is unavailable",
                    )
                except Exception as hosted_exc:  # noqa: BLE001 - continue to baseline
                    hosted_error = str(hosted_exc) or hosted_exc.__class__.__name__
                else:
                    hosted_error = None
            else:
                hosted_error = None
            response = self.fallback.score(request)
            return BackendResult(
                response=response.model_copy(
                    update={
                        "backend": self.fallback.name,
                        "fallback_used": True,
                        "fallback_reason": (
                            self.primary_configuration_error
                            or (f"hosted scorer failed: {hosted_error}" if hosted_error else None)
                            or "no fine-tuned backend is configured"
                        ),
                    }
                ),
                backend=self.fallback.name,
                fallback_used=True,
                fallback_reason=(
                    self.primary_configuration_error
                    or (f"hosted scorer failed: {hosted_error}" if hosted_error else None)
                    or "no fine-tuned backend is configured"
                ),
            )
        try:
            response = self.primary.score(request)
            if not response.scores and not response.abstained_dimensions:
                raise ValueError("primary scorer returned neither scores nor abstentions")
            return BackendResult(
                response=response.model_copy(
                    update={"backend": self.primary.name, "fallback_used": False}
                ),
                backend=self.primary.name,
                fallback_used=False,
            )
        except Exception as exc:  # noqa: BLE001 - backend boundary must fail closed
            primary_error = str(exc) or exc.__class__.__name__
            if self.hosted is not None:
                try:
                    response = self.hosted.score(request)
                    return BackendResult(
                        response=response.model_copy(
                            update={
                                "fallback_used": True,
                                "fallback_reason": f"primary failed: {primary_error}",
                            }
                        ),
                        backend=self.hosted.name,
                        fallback_used=True,
                        fallback_reason=f"primary failed: {primary_error}",
                    )
                except Exception as hosted_exc:  # noqa: BLE001 - continue to deterministic fallback
                    primary_error = f"{primary_error}; hosted failed: {hosted_exc}"
            response = self.fallback.score(request)
            return BackendResult(
                response=response.model_copy(
                    update={
                        "backend": self.fallback.name,
                        "fallback_used": True,
                        "fallback_reason": primary_error,
                    }
                ),
                backend=self.fallback.name,
                fallback_used=True,
                fallback_reason=primary_error,
            )


def _validate_dimension_coverage(response: ScoringResponse) -> None:
    scored = {score.dimension for score in response.scores}
    abstained = set(response.abstained_dimensions)
    if len(scored) != len(response.scores) or len(abstained) != len(response.abstained_dimensions):
        raise RemoteScorerError("remote M10 scorer repeated a dimension")
    expected = set(DimensionName)
    if scored & abstained or scored | abstained != expected:
        raise RemoteScorerError("remote M10 scorer response must account for all six dimensions")


__all__ = [
    "BackendResult",
    "BaselineBackend",
    "ModelRouter",
    "RemoteScorerBackend",
    "RemoteScorerError",
    "ScoringBackend",
]
