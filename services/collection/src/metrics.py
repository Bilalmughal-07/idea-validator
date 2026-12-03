"""Secret-free collection run metrics."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Any


class CollectionMetrics:
    def __init__(self) -> None:
        self.started_at = datetime.now(UTC)
        self.requests: Counter[str] = Counter()
        self.network_requests: Counter[str] = Counter()
        self.cache_hits: Counter[str] = Counter()
        self.successes: Counter[str] = Counter()
        self.failures: Counter[str] = Counter()
        self.cards_seen = 0
        self.cards_written = 0
        self.duplicates_removed = 0

    def record_request(self, source: str, *, cached: bool) -> None:
        self.requests[source] += 1
        if cached:
            self.cache_hits[source] += 1
        else:
            self.network_requests[source] += 1

    def record_success(self, source: str) -> None:
        self.successes[source] += 1

    def record_failure(self, source: str, error_type: str) -> None:
        self.failures[f"{source}:{error_type}"] += 1

    def record_cards(self, *, seen: int, written: int) -> None:
        self.cards_seen = seen
        self.cards_written = written
        self.duplicates_removed = max(0, seen - written)

    def as_dict(self, *, sources: list[str]) -> dict[str, Any]:
        return {
            "started_at": self.started_at.isoformat(),
            "finished_at": datetime.now(UTC).isoformat(),
            "sources": sources,
            "requests": dict(sorted(self.requests.items())),
            "network_requests": dict(sorted(self.network_requests.items())),
            "cache_hits": dict(sorted(self.cache_hits.items())),
            "successes": dict(sorted(self.successes.items())),
            "failures": dict(sorted(self.failures.items())),
            "cards_seen": self.cards_seen,
            "cards_written": self.cards_written,
            "duplicates_removed": self.duplicates_removed,
        }
