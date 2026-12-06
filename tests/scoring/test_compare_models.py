from scripts.compare_models import compare


def _row(model: str, score: float, *, case_type: str | None = None) -> dict[str, object]:
    row: dict[str, object] = {
        "case_id": "case-1",
        "model": model,
        "expected_score": 3,
        "predicted_score": score,
        "json_valid": True,
        "evidence_ids": ["e1"],
        "expected_evidence_ids": ["e1"],
        "predicted_evidence_ids": ["e1"],
        "latency_ms": 10,
        "cost_usd": 0.01,
    }
    if case_type:
        row["case_type"] = case_type
    return row


def test_model_comparison_reports_required_metrics_and_non_help_case() -> None:
    report = compare(
        [
            _row("base", 2, case_type="non_help"),
            _row("fine_tuned", 2, case_type="non_help"),
            _row("hosted", 3, case_type="non_help"),
        ]
    )

    assert report["comparison_complete"] is True
    assert report["metrics"]["hosted"]["mae"] == 0.0
    assert report["non_help_example"]["fine_tuning_helped"] is False


def test_model_comparison_rejects_unpaired_cases() -> None:
    report = compare([_row("base", 2), _row("fine_tuned", 2), _row("hosted", 3)])

    assert report["comparison_complete"] is True

    report = compare([_row("base", 2), _row("fine_tuned", 2)])

    assert report["comparison_complete"] is False
    assert report["incomplete_cases"] == ["case-1"]


def test_model_comparison_rejects_inconsistent_expected_labels() -> None:
    hosted = _row("hosted", 3)
    hosted["expected_score"] = 4

    report = compare([_row("base", 2), _row("fine_tuned", 2), hosted])

    assert report["comparison_complete"] is False
    assert report["inconsistent_cases"] == ["case-1"]


def test_model_comparison_does_not_count_empty_citations() -> None:
    base = _row("base", 2)
    base["predicted_evidence_ids"] = []

    report = compare([base, _row("fine_tuned", 2), _row("hosted", 3)])

    assert report["metrics"]["base"]["real_evidence_id_rate"] == 0.0
