from __future__ import annotations

from scripts.audit_corpus import audit_records


def record(source: str, index: int) -> dict[str, str]:
    url = f"https://{source}.example/items/{index}"
    return {
        "card_id": f"card_{index}",
        "source": source,
        "external_id": str(index),
        "url": url,
        "fetched_at": "2026-12-01T00:00:00+00:00",
        "text": f"Idea {index} with useful source evidence.",
    }


def test_audit_accepts_unique_three_source_records() -> None:
    records = [record(source, index) for index, source in enumerate(("a", "b", "c"), start=1)]
    for item in records:
        item["card_id"] = "card_" + item["source"]
    # Use valid IDs for the audit contract.
    from services.collection.src.ingestion import canonicalize_url, stable_id

    for item in records:
        item["card_id"] = stable_id(item["source"], canonicalize_url(item["url"]))
    report = audit_records(records, minimum_cards=3, minimum_sources=3)
    assert report["passed"] is True


def test_audit_rejects_duplicate_and_missing_provenance() -> None:
    first = record("a", 1)
    from services.collection.src.ingestion import canonicalize_url, stable_id

    first["card_id"] = stable_id(first["source"], canonicalize_url(first["url"]))
    duplicate = dict(first)
    duplicate["external_id"] = "2"
    duplicate["fetched_at"] = ""
    report = audit_records([first, duplicate], minimum_cards=1, minimum_sources=1)
    assert report["passed"] is False
    assert report["checks"]["unique_canonical_urls"] is False
    assert report["checks"]["provenance_complete"] is False
