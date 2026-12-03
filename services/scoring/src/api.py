"""M9 parallel scoring HTTP boundary."""

from fastapi import FastAPI

from .backends import ModelRouter
from .scorer import ScoringRequest, ScoringResponse

app = FastAPI(title="Idea Validator Scoring", version="m9@v1")
router = ModelRouter()


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "scoring", "status": "ok", "version": "m9@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "scoring", "status": "ready", "version": "m9@v1"}


@app.post("/score", response_model=ScoringResponse)
def score(payload: ScoringRequest) -> ScoringResponse:
    return router.score(payload).response
