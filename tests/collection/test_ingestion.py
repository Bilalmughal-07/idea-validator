from __future__ import annotations

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import (
    CardIngestionService,
    canonicalize_url,
    chunk_text,
)


def item(url: str, text: str = "one two three four five six") -> SourceItem:
    return SourceItem(
        source="fixture",
        external_id="1",
        title="Idea",
        summary="Summary",
        url=url,
        text=text,
    )


def test_ingestion_is_idempotent_and_preserves_provenance_chunks() -> None:
    service = CardIngestionService(chunk_size=10)
    source = item("HTTPS://Example.com/path/?utm_source=test&keep=yes")

    first = service.ingest([source])
    second = service.ingest([source])

    assert first.new_cards == 1
    assert first.new_chunks >= 2
    assert second.new_cards == 0
    assert second.duplicate_cards == 1
    assert second.new_chunks == 0
    assert canonicalize_url(source.url) == "https://example.com/path?keep=yes"
    chunk = next(iter(service.store.chunks.values()))
    assert chunk.card_id in service.store.cards
    assert chunk.url == "https://example.com/path?keep=yes"


def test_chunk_text_has_bounded_chunks_and_rejects_invalid_size() -> None:
    chunks = chunk_text("alpha beta gamma delta", 10)
    assert all(len(chunk) <= 10 for chunk in chunks)
    assert " ".join(chunks) == "alpha beta gamma delta"

    try:
        chunk_text("text", 0)
    except ValueError as exc:
        assert "positive" in str(exc)
    else:
        raise AssertionError("chunk_text must reject a non-positive chunk size")
