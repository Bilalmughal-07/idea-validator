from datetime import UTC, datetime, timedelta

import pytest

from schemas import TraceKind
from services.agentops.src.tracing import (
    BudgetExceeded,
    BudgetLimits,
    DriftAnalyzer,
    JsonlTraceStore,
    TraceRecorder,
)


def test_trace_budget_metrics_and_replay_are_deterministic(tmp_path) -> None:
    recorder = TraceRecorder(
        "run_1",
        limits=BudgetLimits(max_steps=2, max_tokens=10, max_pages=2, max_cost_usd=0.5),
        store=JsonlTraceStore(tmp_path / "traces.jsonl"),
    )
    recorder.record(
        agent="collector",
        kind=TraceKind.TOOL_CALL,
        input={"q": "education"},
        output={"ids": ["e1"]},
        tokens_in=2,
        tokens_out=3,
        cost_usd=0.2,
        pages=1,
        cache_hit=True,
    )
    recorder.record(
        agent="verdict",
        kind=TraceKind.DECISION,
        input={"idea": "x"},
        output={"verdict": "GO"},
        tokens_in=1,
        tokens_out=1,
        cost_usd=0.1,
    )

    assert recorder.metrics().steps == 2
    assert recorder.metrics().tokens == 7
    assert recorder.metrics().cache_hits == 1
    assert recorder.replay_outputs() == [{"ids": ["e1"]}, {"verdict": "GO"}]
    assert len(JsonlTraceStore(tmp_path / "traces.jsonl").read("run_1")) == 2
    with pytest.raises(BudgetExceeded, match="step budget"):
        recorder.record(
            agent="extra",
            kind=TraceKind.TOOL_CALL,
            input={},
            output={},
        )


def test_trace_budget_rejects_cost_before_persisting() -> None:
    recorder = TraceRecorder("run_2", limits=BudgetLimits(max_cost_usd=0.1))
    with pytest.raises(BudgetExceeded, match="cost budget"):
        recorder.record(
            agent="model",
            kind=TraceKind.LLM_CALL,
            input={},
            output={},
            cost_usd=0.2,
        )
    assert recorder.records == []


def test_drift_report_covers_freshness_niches_and_verdict_shift() -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    cards = [
        {"fetched_at": now - timedelta(hours=2), "niche_tags": ["education", "ai"]},
        {"fetched_at": now - timedelta(hours=4), "niche_tags": ["ai"]},
    ]

    report = DriftAnalyzer().analyze(
        cards,
        ["GO", "NO-GO", "NO-GO"],
        baseline_distribution={"GO": 0.5, "NO-GO": 0.5},
        now=now,
    )

    assert report.freshness_hours == 3.0
    assert report.niche_coverage == 1.0
    assert report.verdict_distribution == {"GO": 0.333333, "NO-GO": 0.666667}
    assert report.distribution_shift == 0.166667
