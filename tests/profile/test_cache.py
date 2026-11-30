from __future__ import annotations

import time

from services.profile.src.cache import CacheKeyBuilder, InMemoryCache, VersionedCache


def test_cache_tracks_hit_miss_and_expiry() -> None:
    cache = VersionedCache(InMemoryCache(), ttl_seconds=1)

    assert cache.read("k").cache_hit is False
    cache.write("k", {"score": 72})
    assert cache.read("k").value == {"score": 72}
    assert cache.metrics() == {"cache_hits": 1, "cache_misses": 1}

    expiring = VersionedCache(InMemoryCache(), ttl_seconds=0)
    expiring.write("k", "expired")
    time.sleep(0.001)
    assert expiring.read("k").cache_hit is False


def test_cache_keys_include_versions_and_normalize_idea_inputs() -> None:
    first = CacheKeyBuilder.verdict(
        user_id="u1",
        profile_version=1,
        rubric_version="r1",
        config_version="c1",
        idea={"name": "Idea", "tags": ["a", "b"]},
    )
    same = CacheKeyBuilder.verdict(
        user_id="u1",
        profile_version=1,
        rubric_version="r1",
        config_version="c1",
        idea={"tags": ["a", "b"], "name": "Idea"},
    )
    changed_profile = CacheKeyBuilder.verdict(
        user_id="u1",
        profile_version=2,
        rubric_version="r1",
        config_version="c1",
        idea={"name": "Idea", "tags": ["a", "b"]},
    )

    assert first == same
    assert first != changed_profile
    assert CacheKeyBuilder.retrieval(
        query="student pain", filters={"goal": "startup"}, retrieval_version="1"
    ).startswith("retrieval:v1:")
