"""Reuse deterministic M11 decisions for identical decision inputs."""

from pydantic import ValidationError
from redis.exceptions import RedisError

from schemas import Verdict, VerdictRequest
from services.profile.src.cache import CacheKeyBuilder, VersionedCache


class VerdictCache:
    def __init__(self, cache: VersionedCache) -> None:
        self.cache = cache

    def key(self, request: VerdictRequest) -> str:
        decision = request.model_dump(mode="json", exclude={"run_id", "idea_id", "version"})
        return CacheKeyBuilder.verdict(
            user_id=request.profile.user_id,
            profile_version=CacheKeyBuilder.profile_version(request.profile.model_dump(mode="json")),
            rubric_version=",".join(sorted({score.rubric_version for score in request.scores})),
            config_version=request.engine_version,
            idea=decision,
        )

    def read(self, key: str, request: VerdictRequest) -> Verdict | None:
        try:
            hit = self.cache.read(key)
            if not hit.cache_hit:
                return None
            value = Verdict.model_validate(hit.value)
        except (RedisError, ValueError, ValidationError):
            return None
        return value.model_copy(update={
            "run_id": request.run_id, "idea_id": request.idea_id, "version": request.version,
        })

    def write(self, key: str, verdict: Verdict) -> None:
        try:
            self.cache.write(key, verdict.model_dump(mode="json"))
        except RedisError:
            # Caching is an optimization. A Redis outage cannot change the verdict.
            return
