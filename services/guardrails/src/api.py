"""M12 guardrail health and input boundary."""

from fastapi import FastAPI

from .rails import InputRail, InputRailResult

app = FastAPI(title="Idea Validator Guardrails", version="m12@v1")
rail = InputRail()


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "guardrails", "status": "ok", "version": "m12@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "guardrails", "status": "ready", "version": "m12@v1"}


@app.post("/input/check")
def check_input(payload: dict[str, str]) -> InputRailResult:
    return rail.validate(payload.get("text", ""))
