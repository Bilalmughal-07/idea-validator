"""Run deterministic AgenticOps behavior and drift checks for scheduled evaluation."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from time import sleep

from schemas import RunKind, TraceKind
from services.agentops.src.tracing import BudgetExceeded, BudgetLimits, DriftAnalyzer, TraceRecorder
from services.orchestration.src.workflow import StepDefinition, StepStatus, WorkflowOrchestrator


def run_checks() -> dict[str, object]:
    checks: dict[str, bool] = {}

    def slow(_: object) -> str:
        sleep(0.02)
        return "late"

    workflow = WorkflowOrchestrator()
    timeout_run = workflow.start(
        RunKind.VALIDATE,
        {},
        (StepDefinition("timeout", slow, timeout_seconds=0.001, max_retries=1),),
        budget_usd=1.0,
    )
    result = workflow.execute(timeout_run.run_id)
    checks["timeout_stops"] = (
        result.records["timeout"].status == StepStatus.FAILED
        and result.records["timeout"].attempts == 2
    )

    recorder = TraceRecorder("behavior", limits=BudgetLimits(max_cost_usd=0.1))
    try:
        recorder.record(agent="model", kind=TraceKind.LLM_CALL, input={}, output={}, cost_usd=0.2)
    except BudgetExceeded:
        checks["budget_stops"] = True
    else:
        checks["budget_stops"] = False

    now = datetime(2026, 12, 5, tzinfo=UTC)
    drift = DriftAnalyzer().analyze(
        [{"fetched_at": now - timedelta(hours=2), "niche_tags": ["education"]}],
        ["GO", "NO-GO"],
        baseline_distribution={"GO": 0.5, "NO-GO": 0.5},
        now=now,
    )
    checks["drift_report"] = drift.freshness_hours == 2.0 and drift.distribution_shift == 0.0
    return {
        "format": "agent-behavior-evaluation@v1",
        "checks": checks,
        "passed": all(checks.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_checks()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
