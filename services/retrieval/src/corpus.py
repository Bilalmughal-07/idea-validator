"""Load a persisted corpus snapshot into the deterministic retrieval index."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any

from services.collection.src.connectors import SourceItem
from services.collection.src.ingestion import CardIngestionService

from .hybrid import HybridRetriever


class CorpusIndex:
    """Cache a retrieval index and refresh it when the snapshot changes on disk."""

    def __init__(self, path: Path, *, vector_store: Path | None = None) -> None:
        self.path = path
        self.vector_store = vector_store
        self._load_lock = Lock()
        self._signature: tuple[int, int] | None = None
        self._retriever: HybridRetriever | None = None

    def get(self) -> HybridRetriever:
        with self._load_lock:
            return self._get()

    def _get(self) -> HybridRetriever:
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            self._retriever = None
            self._signature = None
            raise
        signature = (stat.st_mtime_ns, stat.st_size)
        if self._retriever is None or signature != self._signature:
            self._retriever = self._load()
            self._signature = signature
        return self._retriever

    def status(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "status": "unavailable",
                "reason": "snapshot_missing",
                "snapshot": self.path.name,
                "card_count": 0,
                "chunk_count": 0,
                "keyword_count": 0,
                "vector_count": 0,
                "vector_dimension": 0,
            }
        try:
            stats = self.get().index_stats
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self._retriever = None
            self._signature = None
            return {
                "status": "unavailable",
                "reason": "snapshot_invalid",
                "error_type": type(exc).__name__,
                "snapshot": self.path.name,
                "card_count": 0,
                "chunk_count": 0,
                "keyword_count": 0,
                "vector_count": 0,
                "vector_dimension": 0,
            }
        return {
            "status": "ready",
            "snapshot": self.path.name,
            "card_count": stats.card_count,
            "chunk_count": stats.chunk_count,
            "keyword_count": stats.keyword_count,
            "vector_count": stats.vector_count,
            "vector_dimension": stats.vector_dimension,
        }

    def _load(self) -> HybridRetriever:
        service = CardIngestionService(chunk_size=800)
        items: list[SourceItem] = []
        with self.path.open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError(f"record at line {line_number} is not an object")
                items.append(_record_to_item(raw, line_number))
        if not items:
            raise ValueError("corpus snapshot is empty")
        service.ingest(items)
        return HybridRetriever(service.store, vector_store=self.vector_store)


def _record_to_item(raw: dict[str, Any], line_number: int) -> SourceItem:
    required = ("source", "external_id", "title", "summary", "url", "text")
    missing = [field for field in required if field not in raw]
    if missing:
        raise ValueError(f"record at line {line_number} is missing required fields")
    published_at = raw.get("published_at")
    parsed_published_at = None
    if published_at:
        if not isinstance(published_at, str):
            raise ValueError(f"record at line {line_number} has an invalid published_at")
        parsed_published_at = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
    niche_tags = raw.get("niche_tags", [])
    if not isinstance(niche_tags, list):
        raise ValueError(f"record at line {line_number} has invalid niche_tags")
    return SourceItem(
        source=str(raw["source"]),
        external_id=str(raw["external_id"]),
        title=str(raw["title"]),
        summary=str(raw["summary"]),
        url=str(raw["url"]),
        text=str(raw["text"]),
        published_at=parsed_published_at,
        niche_tags=tuple(str(tag) for tag in niche_tags),
    )
