"""Version-aware cache abstraction with visible hit/miss metrics."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from threading import Lock
from typing import Protocol, cast

import redis


class CacheBackend(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, ttl_seconds: int) -> None: ...

    def ping(self) -> bool: ...


class InMemoryCache:
    def __init__(self) -> None:
        self._values: dict[str, tuple[float, str]] = {}
        self._lock = Lock()

    def get(self, key: str) -> str | None:
        with self._lock:
            item = self._values.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= time.monotonic():
                del self._values[key]
                return None
            return value

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        with self._lock:
            self._values[key] = (time.monotonic() + ttl_seconds, value)

    def ping(self) -> bool:
        return True


class RedisCache:
    def __init__(self, url: str) -> None:
        self.client = redis.Redis.from_url(
            url, decode_responses=True, socket_connect_timeout=1, socket_timeout=1,
            retry_on_timeout=False,
        )

    def get(self, key: str) -> str | None:
        return cast(str | None, self.client.get(key))

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self.client.setex(key, ttl_seconds, value)

    def ping(self) -> bool:
        return bool(self.client.ping())


@dataclass(frozen=True)
class CacheRead:
    value: object | None
    cache_hit: bool


class VersionedCache:
    def __init__(self, backend: CacheBackend, ttl_seconds: int = 900) -> None:
        self.backend = backend
        self.ttl_seconds = ttl_seconds
        self.hits = 0
        self.misses = 0

    def read(self, key: str) -> CacheRead:
        raw = self.backend.get(key)
        if raw is None:
            self.misses += 1
            return CacheRead(value=None, cache_hit=False)
        self.hits += 1
        return CacheRead(value=json.loads(raw), cache_hit=True)

    def write(self, key: str, value: object) -> None:
        self.backend.set(key, json.dumps(value, separators=(",", ":")), self.ttl_seconds)

    def metrics(self) -> dict[str, int]:
        return {"cache_hits": self.hits, "cache_misses": self.misses}


class CacheKeyBuilder:
    @staticmethod
    def _hash(value: object) -> str:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()[:16]

    @classmethod
    def profile_version(cls, profile: object) -> str:
        """Content version of the full profile snapshot used for the decision."""
        return cls._hash(profile)

    @classmethod
    def verdict(
        cls,
        *,
        user_id: str,
        profile_version: int | str,
        rubric_version: str,
        config_version: str,
        idea: object,
    ) -> str:
        return (
            f"verdict:{user_id}:p{profile_version}:r{rubric_version}:"
            f"c{config_version}:i{cls._hash(idea)}"
        )

    @classmethod
    def retrieval(cls, *, query: str, filters: object, retrieval_version: str) -> str:
        return f"retrieval:v{retrieval_version}:q{cls._hash({'q': query, 'f': filters})}"
