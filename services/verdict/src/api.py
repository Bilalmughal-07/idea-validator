"""M11 HTTP adapter; the domain engine remains independently testable."""

from fastapi import FastAPI

from schemas import HealthResponse, Verdict, VerdictRequest
from schemas.version import CONTRACT_VERSION

from .engine import VerdictEngine

app = FastAPI(title="Idea Validator Verdict Engine", version="0.1.0")
engine = VerdictEngine()


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(service="verdict", status="ok", version="m11@v1")


@app.get("/ready", response_model=HealthResponse)
def ready() -> HealthResponse:
    return HealthResponse(service="verdict", status="ready", version=CONTRACT_VERSION)


@app.post("/verdict", response_model=Verdict)
def verdict(request: VerdictRequest) -> Verdict:
    return engine.evaluate(request)
