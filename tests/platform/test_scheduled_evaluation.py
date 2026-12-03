from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_scheduled_evaluation_contract_passes_without_claiming_live_runs() -> None:
    import scripts.verify_scheduled_evaluation as scheduled

    report = scheduled.verify_scheduled_evaluation()

    assert report["mode"] == "manifest-and-baseline-contract"
    assert report["live_scheduled_runs_verified"] is False
    assert report["passed"] is True
    assert report["missing_checks"] == []


def test_scheduled_evaluation_requires_forbid_concurrency(tmp_path: Path) -> None:
    import scripts.verify_scheduled_evaluation as scheduled

    manifest = scheduled.DEFAULT_MANIFEST.read_text(encoding="utf-8")
    altered = tmp_path / "jobs.yaml"
    altered.write_text(
        manifest.replace("concurrencyPolicy: Forbid", "concurrencyPolicy: Allow", 1),
        encoding="utf-8",
    )

    report = scheduled.verify_scheduled_evaluation(manifest_path=altered)

    assert report["passed"] is False
    assert "concurrency_is_bounded" in report["missing_checks"]


def test_local_scheduled_evaluation_runs_the_real_quality_gate() -> None:
    import scripts.verify_scheduled_evaluation as scheduled

    result = scheduled.run_local_evaluation()

    assert str(scheduled.DEFAULT_CORPUS_INPUT) == result["input"]
    assert result["passed"] == result["quality_gate"]
    if result["returncode"] == 2:
        assert result["dataset"] is None
        assert "corpus snapshot is missing" in result["stderr"]
    else:
        assert result["dataset"] == str(scheduled.DEFAULT_CORPUS_INPUT)
