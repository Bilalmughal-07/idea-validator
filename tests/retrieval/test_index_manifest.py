from __future__ import annotations

from scripts.build_index_manifest import build_manifest
from services.collection.src.ingestion import canonicalize_url, stable_id


def test_index_manifest_reports_cards_chunks_keywords_vectors() -> None:
    url = "https://example.com/one"
    records = [
        {
            "card_id": stable_id("fixture", canonicalize_url(url)),
            "source": "fixture",
            "external_id": "1",
            "title": "Evidence card",
            "summary": "Summary",
            "url": url,
            "text": "evidence card with searchable text",
            "niche_tags": ["education"],
            "published_at": None,
        }
    ]
    manifest = build_manifest(records, snapshot="fixture.jsonl")

    assert manifest["ingestion"]["total_cards"] == 1
    assert manifest["index"]["card_count"] == 1
    assert manifest["index"]["chunk_count"] == 1
    assert manifest["index"]["keyword_count"] > 0
    assert manifest["index"]["vector_count"] == 1
    assert manifest["quality"]["checks"]["stable_ids"] is True
    assert manifest["quality"]["checks"]["unique_canonical_urls"] is True
    assert manifest["quality"]["checks"]["citation_metadata"] is False
