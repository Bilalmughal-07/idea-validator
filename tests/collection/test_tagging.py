from __future__ import annotations

import pytest

from services.collection.src.tagging import infer_niche_tags


def test_tagging_is_deterministic_and_bounded() -> None:
    text = "A student education planning and health clinic workflow"
    assert infer_niche_tags(text, max_tags=2) == ("education", "health")
    assert infer_niche_tags(text, max_tags=2) == infer_niche_tags(text, max_tags=2)


def test_tagging_has_explainable_general_fallback() -> None:
    assert infer_niche_tags("an unrelated idea", max_tags=3) == ("general",)
    with pytest.raises(ValueError):
        infer_niche_tags("idea", max_tags=0)
