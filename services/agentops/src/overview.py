"""Aggregate a bounded run sample without exposing prompts or user data."""

import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

from schemas import RunEventKind
from services.profile.src.run_repository import RunRepository


def read_overview(repository: RunRepository) -> dict[str, Any]:
    runs = repository.recent(100)
    latency: dict[str, list[int]] = defaultdict(list)
    cost = 0.0
    cache_hits = steps = verdicts = fallbacks = approvals = 0
    for run in runs:
        if run.snapshot.verdict is not None:
            verdicts += 1
            cost += sum(record.cost_usd for record in run.trace)
        approvals += int(any(
            event.kind == RunEventKind.APPROVAL_REQUIRED for event in run.snapshot.events
        ))
        for record in run.trace:
            steps += 1
            cache_hits += int(record.cache_hit)
            if record.latency_ms > 0:
                latency[record.agent].append(record.latency_ms)
            if isinstance(record.output, dict) and record.output.get("fallback_used") is True:
                fallbacks += 1
    report_path = os.getenv("INGESTION_DRIFT_REPORT", "").strip()
    drift = None
    if report_path:
        try:
            saved = json.loads(Path(report_path).read_text(encoding="utf-8"))
            drift = {
                key: saved[key] for key in (
                    "observed_at", "card_count", "covered_niches", "freshness_hours",
                    "verdict_distribution", "distribution_shift",
                )
            }
        except FileNotFoundError:
            pass
    return {
        "sample_runs": len(runs),
        "verdict_runs": verdicts,
        "cost_per_verdict_usd": round(cost / verdicts, 8) if verdicts else None,
        "mean_latency_ms": {
            name: round(sum(values) / len(values)) for name, values in latency.items()
        },
        "trace_cache_hit_rate": round(cache_hits / steps, 4) if steps else None,
        "model_fallbacks": fallbacks,
        "runs_requiring_approval": approvals,
        "ingestion_drift": drift,
    }
