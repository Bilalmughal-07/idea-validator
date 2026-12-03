from scripts.build_finetuning_dataset import audit_records, build_records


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
