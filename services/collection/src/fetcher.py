"""Policy-bound raw fetch primitive for the M5 internet boundary."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from .connectors import HttpxTransport, Transport
from .metrics import CollectionMetrics
from .policy import (
    HostRateLimiter,
    PolicyViolation,
    ResponseCache,
    SourcePolicy,
    sanitize_untrusted_text,
)


@dataclass(frozen=True)
class FetchResult:
    url: str
    host: str
    text: str
    cached: bool
    truncated: bool


class PolicyFetcher:
    """Fetch allowed public URLs with rate, cache, timeout, and sanitization controls."""

    def __init__(
        self,
        *,
        policy: SourcePolicy,
        transport: Transport | None = None,
        cache: ResponseCache | None = None,
        metrics: CollectionMetrics | None = None,
        max_content_chars: int = 100_000,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_content_chars < 1:
            raise ValueError("max_content_chars must be positive")
        self.policy = policy
        self.transport = transport or HttpxTransport()
        self.cache = cache or ResponseCache()
        self.metrics = metrics
        self.rate_limiter = HostRateLimiter(policy.min_interval_seconds)
        self.max_content_chars = max_content_chars
        self.sleep = sleep

    def fetch(self, url: str) -> FetchResult:
        host = self.policy.validate_url(url)
        cached = self.cache.get(url)
        if self.metrics is not None:
            self.metrics.record_request("fetch", cached=cached is not None)
        if cached is not None:
            return FetchResult(url, host, cached, True, False)
        if not self.rate_limiter.allow(host):
            if self.metrics is not None:
                self.metrics.record_failure("fetch", "PolicyViolation")
            raise PolicyViolation(f"rate limit is active for host: {host}")
        raw_text: str | None = None
        for attempt in range(self.policy.max_attempts):
            try:
                raw_text = self.transport.get(
                    url,
                    headers={"User-Agent": self.policy.user_agent, "Accept": "text/plain, */*"},
                    timeout=self.policy.timeout_seconds,
                )
                break
            except (httpx.HTTPError, OSError, TimeoutError) as exc:
                if self.metrics is not None:
                    self.metrics.record_failure("fetch", type(exc).__name__)
                if attempt + 1 == self.policy.max_attempts:
                    raise
                self.sleep(self.policy.backoff_seconds * (2**attempt))
        if raw_text is None:
            raise RuntimeError("source transport returned no response")
        safe_text = sanitize_untrusted_text(raw_text)
        truncated = len(safe_text) > self.max_content_chars
        safe_text = safe_text[: self.max_content_chars]
        self.cache.put(url, safe_text)
        if self.metrics is not None:
            self.metrics.record_success("fetch")
        return FetchResult(url, host, safe_text, False, truncated)
