"""M9 parallel scoring HTTP boundary."""

from fastapi import FastAPI

from .backends import ModelRouter
from .scorer import ScoringRequest, ScoringResponse

app = FastAPI(title="Idea Validator Scoring", version="m9-m10@v1")
router = ModelRouter.from_environment()


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "scoring", "status": "ok", "version": "m9-m10@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    # Baseline scoring is an explicit supported mode; this must not be read as M10-model readiness.
    return {"service": "scoring", "status": "ready", "version": "m9-m10@v1"}


@app.get("/model-status")
def model_status() -> dict[str, str | bool]:
    """Expose whether a remote M10 primary is configured separately from service readiness."""

    return router.model_status()


@app.post("/score", response_model=ScoringResponse)
def score(payload: ScoringRequest) -> ScoringResponse:
    return router.score(payload).response
