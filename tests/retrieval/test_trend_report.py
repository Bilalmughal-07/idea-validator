from __future__ import annotations

from datetime import date

from scripts.build_trend_report import build_report
from services.collection.src.ingestion import canonicalize_url, stable_id


def test_trend_report_rebuilds_cards_and_emits_monthly_summaries() -> None:
    records = []
    for index, month in enumerate((1, 2, 2, 3, 3, 3), start=1):
        url = f"https://example.com/{index}"
        records.append(
            {
                "card_id": stable_id("fixture", canonicalize_url(url)),
                "source": "fixture",
                "external_id": str(index),
                "title": "Education planning idea",
                "summary": "student education",
                "url": url,
                "text": "student education planning",
                "published_at": f"2026-0{month}-10T00:00:00+00:00",
                "niche_tags": [],
            }
        )
    report = build_report(
        records,
        start_month=date(2026, 1, 1),
        months=3,
        niches=("education", "missing"),
    )

    trends = {item["niche"]: item for item in report["trends"]}
    assert report["tagged_card_count"] == 6
    assert report["quality"]["all_cards_tagged"] is True
    assert report["quality"]["publication_date_coverage"] == 1.0
    assert trends["education"]["classification"] == "rising"
    assert trends["missing"]["classification"] == "gap"
