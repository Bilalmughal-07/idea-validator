"""M8 agent-behavior health boundary."""

from fastapi import FastAPI

app = FastAPI(title="Idea Validator Agent Behaviors", version="m8@v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "agents", "status": "ok", "version": "m8@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "agents", "status": "ready", "version": "m8@v1"}
