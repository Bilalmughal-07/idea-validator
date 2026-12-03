"""M10 model backend routing with an explicit deterministic fallback."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .scorer import ParallelScoringService, ScoringRequest, ScoringResponse


class ScoringBackend(Protocol):
    name: str

    def score(self, request: ScoringRequest) -> ScoringResponse:
        """Return schema-valid scores or raise when the backend is unavailable."""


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
        fallback: ScoringBackend | None = None,
    ) -> None:
        self.primary = primary
        self.fallback = fallback or BaselineBackend()

    def score(self, request: ScoringRequest) -> BackendResult:
        if self.primary is None:
            response = self.fallback.score(request)
            return BackendResult(
                response=response.model_copy(
                    update={"backend": self.fallback.name, "fallback_used": True}
                ),
                backend=self.fallback.name,
                fallback_used=True,
                fallback_reason="no fine-tuned backend is configured",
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
            response = self.fallback.score(request)
            return BackendResult(
                response=response.model_copy(
                    update={"backend": self.fallback.name, "fallback_used": True}
                ),
                backend=self.fallback.name,
                fallback_used=True,
                fallback_reason=str(exc) or exc.__class__.__name__,
            )


__all__ = ["BackendResult", "BaselineBackend", "ModelRouter", "ScoringBackend"]
