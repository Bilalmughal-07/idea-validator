import pytest

from scripts.evaluate_verdict_labels import evaluate


def test_human_verdict_evaluation_reports_false_go_cases() -> None:
    rows = [
        {
            "idea_id": f"idea-{index}",
            "human_verdict": expected,
            "system_verdict": actual,
            "reviewer": "reviewer-1",
            "reviewed_at": "2026-12-05T00:00:00Z",
        }
        for index, (expected, actual) in enumerate(
            [("GO", "GO"), ("NO-GO", "GO"), ("PIVOT", "PIVOT"), ("INSUFFICIENT_EVIDENCE", "NO-GO")]
        )
    ]

    report = evaluate(rows)

    assert report["case_count"] == 4
    assert report["false_go_cases"] == ["idea-1"]


def test_human_verdict_evaluation_rejects_unlabelled_short_input() -> None:
    with pytest.raises(ValueError, match="human-labelled cases"):
        evaluate([], minimum_cases=1)
