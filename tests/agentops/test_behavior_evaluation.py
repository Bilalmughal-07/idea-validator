from scripts.evaluate_agent_behavior import run_checks


def test_behavior_evaluation_runs_real_bounded_checks() -> None:
    report = run_checks()

    assert report["passed"] is True
    assert report["checks"] == {
        "timeout_stops": True,
        "budget_stops": True,
        "drift_report": True,
    }
