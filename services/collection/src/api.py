"""M4/M5/M6 service health, collection controls, and policy boundary."""

from __future__ import annotations

import os
from collections.abc import Iterable
from importlib import import_module
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .connectors import ConnectorError, M5Transport, SourceItem
from .fetcher import FetchResult, PolicyFetcher
from .hosted_scorer import hosted_score
from .metrics import CollectionMetrics
from .policy import PolicyViolation, SourcePolicy

app = FastAPI(title="Idea Validator Collection Service", version="m4-m5-m6@v1")
tool_app = FastAPI(title="Idea Validator Tool Gateway", version="m5@v1")
tool_app.post("/score")(hosted_score)
CORPUS_OUTPUT_PATH = Path(
    os.getenv("CORPUS_OUTPUT_PATH", "/var/lib/idea-validator/corpus/cards.jsonl")
)
collection_lock = Lock()
last_collection_run: dict[str, Any] | None = None
fetch_metrics = CollectionMetrics()
policy = SourcePolicy(
    allowed_hosts=frozenset({"hacker-news.firebaseio.com", "api.github.com", "dev.to"})
)
fetcher = PolicyFetcher(policy=policy, metrics=fetch_metrics)


def collect_items(
    *,
    target: int,
    min_interval: float,
    timeout: float,
    max_runtime_seconds: float,
    metrics: CollectionMetrics,
) -> list[SourceItem]:
    """Load the CLI collector lazily so the service and script remain independently runnable."""

    collector = import_module("scripts.collect_corpus")
    return collector.collect_items(  # type: ignore[no-any-return]
        target=target,
        min_interval=min_interval,
        timeout=timeout,
        max_runtime_seconds=max_runtime_seconds,
        metrics=metrics,
    )


def write_snapshot(items: Iterable[SourceItem], output: Path) -> int:
    collector = import_module("scripts.collect_corpus")
    return collector.write_snapshot(  # type: ignore[no-any-return]
        items,
        output,
        manifest_output=output.with_name(f"{output.stem}.manifest.json"),
        manifest_metadata={"trigger": "approved_on_demand_collection"},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"service": "collection", "status": "ok", "version": "m4-m5-m6@v1"}


@app.get("/ready")
def ready() -> dict[str, str]:
    return {"service": "collection", "status": "ready", "version": "m4-m5-m6@v1"}


@tool_app.get("/health")
def tool_health() -> dict[str, str]:
    return {"service": "tool-gateway", "status": "ok", "version": "m5@v1"}


@tool_app.get("/ready")
def tool_ready() -> dict[str, str]:
    return {"service": "tool-gateway", "status": "ready", "version": "m5@v1"}


class CollectionRequest(BaseModel):
    """Bounded request for an explicitly approved on-demand collection run."""

    approved: bool = False
    target: int = Field(default=1500, ge=3, le=1500)
    min_interval: float = Field(default=0.25, ge=0.0, le=60.0)
    timeout: float = Field(default=10.0, gt=0.0, le=60.0)
    max_runtime_seconds: float = Field(default=300.0, gt=0.0, le=1_800.0)


class FetchRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2_048)


@app.post("/collect")
def collect(request: CollectionRequest) -> dict[str, Any]:
    """Run bounded collection only after the caller explicitly approves it."""

    if not request.approved:
        raise HTTPException(status_code=428, detail="explicit collection approval is required")
    if not collection_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="collection run already in progress")

    global last_collection_run
    metrics = CollectionMetrics()
    try:
        items = collect_items(
            target=request.target,
            min_interval=request.min_interval,
            timeout=request.timeout,
            max_runtime_seconds=request.max_runtime_seconds,
            metrics=metrics,
        )
        written = write_snapshot(items, CORPUS_OUTPUT_PATH)
        last_collection_run = {
            "status": "completed",
            "target": request.target,
            "cards": written,
            "sources": sorted({item.source for item in items}),
            "output": str(CORPUS_OUTPUT_PATH),
            "metrics": metrics.as_dict(sources=sorted({item.source for item in items})),
        }
        return last_collection_run
    except Exception as exc:
        last_collection_run = {
            "status": "failed",
            "target": request.target,
            "error_type": type(exc).__name__,
            "metrics": metrics.as_dict(sources=[]),
        }
        raise HTTPException(status_code=502, detail="collection run failed") from exc
    finally:
        collection_lock.release()


@app.get("/collect/metrics")
def collection_metrics() -> dict[str, Any]:
    """Return the last run's secret-free status and source metrics."""

    return last_collection_run or {"status": "never_run"}


@app.post("/fetch")
def fetch(request: FetchRequest) -> dict[str, Any]:
    upstream = M5Transport.configured()
    if upstream is None:
        return tool_fetch(request)
    try:
        return upstream.call("POST", "/fetch", {"url": request.url})
    except PolicyViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ConnectorError as exc:
        raise HTTPException(status_code=502, detail="source fetch failed") from exc


@tool_app.post("/fetch")
def tool_fetch(request: FetchRequest) -> dict[str, Any]:
    try:
        result = fetcher.fetch(request.url)
    except PolicyViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="source fetch failed") from exc
    return _fetch_response(result)


@app.get("/fetch/metrics")
def fetch_metrics_report() -> dict[str, Any]:
    upstream = M5Transport.configured()
    if upstream is None:
        return tool_fetch_metrics()
    try:
        return upstream.call("GET", "/fetch/metrics")
    except ConnectorError as exc:
        raise HTTPException(status_code=502, detail="tool gateway metrics unavailable") from exc


@tool_app.post("/source-json")
def tool_source_json(request: FetchRequest) -> dict[str, Any]:
    try:
        return _fetch_response(fetcher.source_json(request.url))
    except PolicyViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="source fetch failed") from exc


@tool_app.get("/fetch/metrics")
def tool_fetch_metrics() -> dict[str, Any]:
    return fetch_metrics.as_dict(sources=["fetch", "source_json"])


def _fetch_response(result: FetchResult) -> dict[str, Any]:
    return {
        "url": result.url,
        "host": result.host,
        "text": result.text,
        "cached": result.cached,
        "truncated": result.truncated,
    }


@app.get("/policy/check")
@tool_app.get("/policy/check")
def check_policy(url: str) -> dict[str, str | bool]:
    try:
        host = policy.validate_url(url)
    except PolicyViolation as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {"allowed": True, "host": host}
