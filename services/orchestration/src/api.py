"""Health boundary for the M3 orchestration service."""

from fastapi import FastAPI

app = FastAPI(title="Idea Validator Orchestration", version="m3@v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "orchestration", "status": "ok", "version": "m3@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "orchestration", "status": "ready", "version": "m3@v1"}
