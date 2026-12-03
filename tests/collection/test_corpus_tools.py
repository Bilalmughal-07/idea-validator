from __future__ import annotations

from datetime import UTC, datetime

from scripts.audit_corpus import audit_manifest, audit_records, read_records
from scripts.collect_corpus import write_snapshot
from services.collection.src.connectors import SourceItem


def record(source: str, index: int) -> dict[str, str]:
    url = f"https://{source}.example/items/{index}"
    return {
        "card_id": f"card_{index}",
        "source": source,
        "external_id": str(index),
        "url": url,
        "published_at": "2026-11-30T00:00:00+00:00",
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


def test_snapshot_manifest_binds_hash_inventory_and_schema(tmp_path) -> None:
    snapshot = tmp_path / "cards.jsonl"
    manifest = tmp_path / "cards.manifest.json"
    write_snapshot(
        [
            SourceItem(
                source="github",
                external_id="1",
                title="Example",
                summary="Example summary",
                url="https://github.com/example/project",
                text="Public project evidence",
                published_at=datetime(2026, 11, 30, tzinfo=UTC),
            )
        ],
        snapshot,
        manifest_output=manifest,
    )

    records = read_records(snapshot)
    report = audit_manifest(snapshot, manifest, records)

    assert report["passed"] is True
    snapshot.write_text(snapshot.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert audit_manifest(snapshot, manifest, records)["passed"] is False
