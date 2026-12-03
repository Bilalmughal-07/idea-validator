"""Internal M13 trace read and metrics boundary."""

from fastapi import FastAPI, HTTPException

from schemas import TraceRecord

app = FastAPI(title="Idea Validator AgenticOps", version="m13@v1")
_records: dict[str, list[TraceRecord]] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "agentops", "status": "ok", "version": "m13@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "agentops", "status": "ready", "version": "m13@v1"}


@app.post("/trace", response_model=TraceRecord)
def append_trace(record: TraceRecord) -> TraceRecord:
    _records.setdefault(record.run_id, []).append(record)
    return record


@app.get("/runs/{run_id}/trace", response_model=list[TraceRecord])
def get_trace(run_id: str) -> list[TraceRecord]:
    if run_id not in _records:
        raise HTTPException(status_code=404, detail="run trace not found")
    return _records[run_id]


@app.get("/metrics")
def metrics() -> dict[str, int | float | str]:
    all_records = [record for records in _records.values() for record in records]
    return {
        "service": "agentops",
        "runs": len(_records),
        "steps": len(all_records),
        "cost_usd": round(sum(record.cost_usd for record in all_records), 8),
        "cache_hits": sum(record.cache_hit for record in all_records),
        "errors": sum(record.error is not None for record in all_records),
    }
