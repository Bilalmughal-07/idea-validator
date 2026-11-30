"""Deterministic hybrid retrieval with filters, citations, and versioned cache keys."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from services.collection.src.ingestion import CardRecord, InMemoryIngestionStore


class SemanticScorer(Protocol):
    def score(self, query: str, text: str) -> float: ...


class TokenOverlapScorer:
    """Semantic-compatible deterministic scorer used until an embedding index is configured."""

    def score(self, query: str, text: str) -> float:
        query_tokens = _tokens(query)
        text_tokens = _tokens(text)
        if not query_tokens or not text_tokens:
            return 0.0
        return len(query_tokens & text_tokens) / len(query_tokens | text_tokens)


@dataclass(frozen=True)
class RetrievalFilters:
    sources: frozenset[str] = frozenset()
    niches: frozenset[str] = frozenset()
    start_date: date | None = None
    end_date: date | None = None


@dataclass(frozen=True)
class EvidenceHit:
    evidence_id: str
    card_id: str
    source: str
    url: str
    text: str
    score: float
    lexical_score: float
    semantic_score: float
    published_at: datetime | None
    niche_tags: tuple[str, ...]


class RetrievalCache:
    def __init__(self) -> None:
        self._values: dict[str, tuple[EvidenceHit, ...]] = {}

    def get(self, key: str) -> tuple[EvidenceHit, ...] | None:
        return self._values.get(key)

    def put(self, key: str, value: tuple[EvidenceHit, ...]) -> None:
        self._values[key] = value


class HybridRetriever:
    def __init__(
        self,
        store: InMemoryIngestionStore,
        *,
        semantic_scorer: SemanticScorer | None = None,
        lexical_weight: float = 0.6,
        cache: RetrievalCache | None = None,
    ) -> None:
        if not 0 <= lexical_weight <= 1:
            raise ValueError("lexical_weight must be between 0 and 1")
        self.store = store
        self.semantic_scorer = semantic_scorer or TokenOverlapScorer()
        self.lexical_weight = lexical_weight
        self.cache = cache or RetrievalCache()

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        filters: RetrievalFilters | None = None,
        retrieval_version: str = "v1",
    ) -> list[EvidenceHit]:
        if not query.strip():
            raise ValueError("query must not be empty")
        if top_k < 1:
            raise ValueError("top_k must be positive")
        active_filters = filters or RetrievalFilters()
        key = _cache_key(query, top_k, active_filters, retrieval_version)
        cached = self.cache.get(key)
        if cached is not None:
            return list(cached)

        query_tokens = _tokens(query)
        hits: list[EvidenceHit] = []
        for chunk in self.store.chunks.values():
            card = self.store.cards[chunk.card_id]
            if not _matches(card, active_filters):
                continue
            searchable = f"{card.title} {card.summary} {chunk.text}"
            lexical = _lexical_score(query_tokens, searchable)
            semantic = self.semantic_scorer.score(query, searchable)
            score = self.lexical_weight * lexical + (1 - self.lexical_weight) * semantic
            if score <= 0:
                continue
            hits.append(
                EvidenceHit(
                    evidence_id=chunk.chunk_id,
                    card_id=card.card_id,
                    source=card.source,
                    url=chunk.url,
                    text=chunk.text,
                    score=score,
                    lexical_score=lexical,
                    semantic_score=semantic,
                    published_at=card.published_at
                    if isinstance(card.published_at, datetime)
                    else None,
                    niche_tags=card.niche_tags,
                )
            )
        hits.sort(key=lambda hit: (-hit.score, hit.card_id, hit.evidence_id))
        result = tuple(hits[:top_k])
        self.cache.put(key, result)
        return list(result)


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.casefold()))


def _lexical_score(query_tokens: set[str], text: str) -> float:
    if not query_tokens:
        return 0.0
    return len(query_tokens & _tokens(text)) / len(query_tokens)


def _matches(card: CardRecord, filters: RetrievalFilters) -> bool:
    if filters.sources and card.source not in filters.sources:
        return False
    if filters.niches and not filters.niches.intersection(card.niche_tags):
        return False
    if filters.start_date and (
        not isinstance(card.published_at, datetime) or card.published_at.date() < filters.start_date
    ):
        return False
    if filters.end_date and (
        not isinstance(card.published_at, datetime) or card.published_at.date() > filters.end_date
    ):
        return False
    return True


def _cache_key(query: str, top_k: int, filters: RetrievalFilters, retrieval_version: str) -> str:
    value = {
        "query": query.casefold().strip(),
        "top_k": top_k,
        "sources": sorted(filters.sources),
        "niches": sorted(filters.niches),
        "start": filters.start_date.isoformat() if filters.start_date else None,
        "end": filters.end_date.isoformat() if filters.end_date else None,
        "version": retrieval_version,
    }
    digest = hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:20]
    return f"retrieval:{retrieval_version}:{digest}"
