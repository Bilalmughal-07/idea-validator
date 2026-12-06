"""M9 parallel scoring HTTP boundary."""

import os

from fastapi import FastAPI, HTTPException

from .backends import ModelRouter
from .scorer import ScoringRequest, ScoringResponse

app = FastAPI(title="Idea Validator Scoring", version="m9-m10@v1")
router = ModelRouter.from_environment()


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "scoring", "status": "ok", "version": "m9-m10@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if os.getenv("M10_REQUIRE_PRIMARY") == "1" and router.primary is None:
        raise HTTPException(status_code=503, detail="required M10 primary is unavailable")
    return {"service": "scoring", "status": "ready", "version": "m9-m10@v1"}


@app.get("/model-status")
def model_status() -> dict[str, str | bool]:
    """Expose whether a remote M10 primary is configured separately from service readiness."""

    return router.model_status()


@app.post("/score", response_model=ScoringResponse)
def score(payload: ScoringRequest) -> ScoringResponse:
    return router.score(payload).response
