import json

import pytest

from scripts.build_finetuning_dataset import audit_records, build_records, load_labeled_records


def test_m10_starter_dataset_covers_dimensions_levels_and_splits() -> None:
    records = build_records()
    audit = audit_records(records)

    assert audit["example_count"] == 300
    assert audit["idea_count"] == 50
    assert audit["dimension_count"] == 6
    assert audit["score_levels"] == [0, 1, 2, 3, 4, 5]
    assert audit["split_idea_overlap_count"] == 0
    assert audit["hand_checked_count"] == 0
    assert audit["ready_for_training"] is False


def test_real_dataset_loader_applies_only_explicit_hand_check_manifest(tmp_path) -> None:
    input_path = tmp_path / "labels.jsonl"
    input_path.write_text(
        json.dumps(
            {
                "idea_id": "idea-1",
                "idea": "A privacy-first campus assistant",
                "dimension": "demand_pain",
                "score": 4,
                "confidence": 0.9,
                "evidence_ids": ["card-1"],
                "evidence": "Students report a recurring scheduling problem.",
                "split": "train",
                "label_source": "reviewed_source_record",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    manifest_path = tmp_path / "checks.jsonl"
    manifest_path.write_text(
        json.dumps(
            {
                "example_id": "idea-1::demand_pain",
                "reviewer": "reviewer-1",
                "reviewed_at": "2026-12-05T00:00:00Z",
                "decision": "accept",
                "notes": "Evidence supports the assigned level.",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    rows = load_labeled_records(input_path, manifest_path)

    assert rows[0]["hand_checked"] is True
    assert rows[0]["hand_check_reviewer"] == "reviewer-1"
    assert rows[0]["example_id"] == "idea-1::demand_pain"


def test_checked_rows_without_reviewer_metadata_are_rejected(tmp_path) -> None:
    input_path = tmp_path / "labels.jsonl"
    input_path.write_text(
        json.dumps(
            {
                "idea_id": "idea-1",
                "idea": "A campus assistant",
                "dimension": "demand_pain",
                "score": 2,
                "evidence_ids": ["card-1"],
                "evidence": "A source record.",
                "split": "train",
                "hand_checked": True,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="needs reviewer metadata"):
        load_labeled_records(input_path)


def test_verdict_evaluation_ideas_are_excluded_from_training(tmp_path) -> None:
    input_path = tmp_path / "labels.jsonl"
    input_path.write_text(
        json.dumps(
            {
                "idea_id": "evaluation-idea",
                "idea": "A labelled verdict case",
                "dimension": "risk",
                "score": 1,
                "evidence_ids": ["card-1"],
                "evidence": "A source record.",
                "split": "test",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="cannot enter the training dataset"):
        load_labeled_records(input_path, excluded_idea_ids={"evaluation-idea"})
