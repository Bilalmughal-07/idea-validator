"""M6 deterministic card normalization, deduplication, and chunking."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .connectors import SourceItem


@dataclass(frozen=True)
class CardRecord:
    card_id: str
    source: str
    external_id: str
    title: str
    summary: str
    url: str
    text: str
    published_at: datetime | None = None
    niche_tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: str
    card_id: str
    source: str
    url: str
    text: str
    ordinal: int


@dataclass(frozen=True)
class IngestionResult:
    new_cards: int
    duplicate_cards: int
    new_chunks: int
    total_cards: int


class InMemoryIngestionStore:
    def __init__(self) -> None:
        self.cards: dict[str, CardRecord] = {}
        self.chunks: dict[str, ChunkRecord] = {}


class CardIngestionService:
    def __init__(
        self, store: InMemoryIngestionStore | None = None, *, chunk_size: int = 800
    ) -> None:
        self.store = store or InMemoryIngestionStore()
        self.chunk_size = chunk_size

    def ingest(self, items: list[SourceItem]) -> IngestionResult:
        new_cards = 0
        duplicate_cards = 0
        new_chunks = 0
        for item in items:
            canonical_url = canonicalize_url(item.url)
            card_id = stable_id(item.source, canonical_url)
            if card_id in self.store.cards:
                duplicate_cards += 1
                continue
            card = CardRecord(
                card_id=card_id,
                source=item.source,
                external_id=item.external_id,
                title=item.title.strip(),
                summary=item.summary.strip(),
                url=canonical_url,
                text=item.text.strip(),
                published_at=item.published_at,
                niche_tags=item.niche_tags,
            )
            self.store.cards[card_id] = card
            new_cards += 1
            for ordinal, text in enumerate(chunk_text(card.text, self.chunk_size)):
                chunk_id = f"{card_id}:c{ordinal}"
                if chunk_id not in self.store.chunks:
                    self.store.chunks[chunk_id] = ChunkRecord(
                        chunk_id=chunk_id,
                        card_id=card_id,
                        source=card.source,
                        url=card.url,
                        text=text,
                        ordinal=ordinal,
                    )
                    new_chunks += 1
        return IngestionResult(new_cards, duplicate_cards, new_chunks, len(self.store.cards))


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = [
        (key, value) for key, value in parse_qsl(parts.query) if not key.lower().startswith("utm_")
    ]
    path = re.sub(r"/{2,}", "/", parts.path or "/").rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def stable_id(source: str, canonical_url: str) -> str:
    digest = hashlib.sha256(f"{source}:{canonical_url}".encode()).hexdigest()[:20]
    return f"card_{digest}"


def chunk_text(text: str, chunk_size: int) -> list[str]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    words = text.split()
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for word in words:
        additional = len(word) + (1 if current else 0)
        if current and length + additional > chunk_size:
            chunks.append(" ".join(current))
            current = []
            length = 0
        current.append(word)
        length += len(word) + (1 if length else 0)
    if current:
        chunks.append(" ".join(current))
    return chunks
