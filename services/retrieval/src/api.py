"""M6/M7 service health boundary."""

from fastapi import FastAPI

app = FastAPI(title="Idea Validator Retrieval Service", version="m6-m7@v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "retrieval", "status": "ok", "version": "m6-m7@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "retrieval", "status": "ready", "version": "m6-m7@v1"}
