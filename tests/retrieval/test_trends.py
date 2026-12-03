from __future__ import annotations

from datetime import UTC, datetime

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService
from services.retrieval.src.trends import TrendAnalyzer


def test_trend_analyzer_classifies_rising_saturated_and_gap_niches() -> None:
    service = CardIngestionService()
    items: list[SourceItem] = []
    for index, month in enumerate((1, 2, 3, 3), start=1):
        items.append(
            SourceItem(
                source="fixture",
                external_id=f"edu-{index}",
                title="Education idea",
                summary="Education",
                url=f"https://example.com/edu-{index}",
                text="education",
                published_at=datetime(2026, month, 10, tzinfo=UTC),
                niche_tags=("education",),
            )
        )
    for index in range(8):
        items.append(
            SourceItem(
                source="fixture",
                external_id=f"retail-{index}",
                title="Retail idea",
                summary="Retail",
                url=f"https://example.com/retail-{index}",
                text="retail",
                published_at=datetime(2026, 1, 11, tzinfo=UTC),
                niche_tags=("retail",),
            )
        )
    service.ingest(items)

    summaries = TrendAnalyzer(saturation_count=8).analyze(
        list(service.store.cards.values()),
        niches=["education", "retail", "missing"],
        start_month=datetime(2026, 1, 1).date(),
        months=3,
    )
    by_niche = {summary.niche: summary for summary in summaries}

    assert by_niche["education"].classification == "rising"
    assert by_niche["retail"].classification == "saturated"
    assert by_niche["missing"].classification == "gap"
    assert by_niche["missing"].gap
