"""Internal M13 trace read and metrics boundary."""

import os
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from schemas import RunStatus, TraceRecord
from services.profile.src.run_repository import RunTotals, default_run_repository

from .overview import read_overview

app = FastAPI(title="Idea Validator AgenticOps", version="m13@v1")
_records: dict[str, list[TraceRecord]] = {}
repository = default_run_repository() if os.getenv("RUN_DATABASE_URL", "").strip() else None


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "agentops", "status": "ok", "version": "m13@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if repository is not None:
        repository.check()
    return {"service": "agentops", "status": "ready", "version": "m13@v1"}


@app.exception_handler(SQLAlchemyError)
def trace_database_unavailable(_: Request, __: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "trace storage is unavailable"})


@app.post("/trace", response_model=TraceRecord)
def append_trace(record: TraceRecord) -> TraceRecord:
    if repository is not None:
        checkpoint = repository.get(record.run_id)
        if checkpoint is None:
            raise HTTPException(status_code=404, detail="run trace not found")
        if checkpoint.data.snapshot.status not in {RunStatus.COMPLETED, RunStatus.FAILED}:
            raise HTTPException(status_code=409, detail="run trace is still managed by the worker")
        existing = checkpoint.data.trace
        if record in existing:
            return record
        if record.step_id != len(existing) + 1:
            raise HTTPException(status_code=409, detail="trace step must use the next sequence")
        data = checkpoint.data.model_copy(update={"trace": (*existing, record)})
        if repository.replace(checkpoint, data) is None:
            raise HTTPException(status_code=409, detail="trace changed; retry the append")
        return record
    _records.setdefault(record.run_id, []).append(record)
    return record


@app.get("/runs/{run_id}/trace", response_model=list[TraceRecord])
def get_trace(run_id: str) -> list[TraceRecord]:
    if repository is not None:
        stored = repository.trace(run_id)
        if stored is None:
            raise HTTPException(status_code=404, detail="run trace not found")
        return list(stored)
    if run_id not in _records:
        raise HTTPException(status_code=404, detail="run trace not found")
    return _records[run_id]


@app.get("/runs/{run_id}/replay")
def replay(run_id: str) -> list[object]:
    """Return persisted outputs in step order without invoking tools or models."""

    records = get_trace(run_id)
    if [record.step_id for record in records] != list(range(1, len(records) + 1)):
        raise HTTPException(status_code=409, detail="trace sequence is not replayable")
    return [record.output for record in records]


@app.get("/totals")
def totals() -> RunTotals:
    if repository is not None:
        return repository.totals()
    all_records = [record for records in _records.values() for record in records]
    return RunTotals(
        len(_records), len(all_records), sum(record.cost_usd for record in all_records),
        sum(record.cache_hit for record in all_records),
        sum(record.error is not None for record in all_records),
    )


@app.get("/metrics")
def metrics() -> dict[str, int | float | str]:
    counts = totals()
    return {
        "service": "agentops",
        "runs": counts.runs_created,
        "steps": counts.trace_steps,
        "cost_usd": round(counts.trace_cost_usd, 8),
        "cache_hits": counts.trace_cache_hits,
        "errors": counts.trace_errors,
    }


@app.get("/overview")
def overview() -> dict[str, Any]:
    return read_overview(repository if repository is not None else default_run_repository())
