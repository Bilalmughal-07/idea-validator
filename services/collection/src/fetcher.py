"""Policy-bound raw fetch primitive for the M5 internet boundary."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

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

    def source_json(self, url: str) -> FetchResult:
        """Read only the documented collection API routes and preserve JSON structure."""

        host = self.policy.validate_url(url)
        parsed = urlsplit(url)
        endpoint = {
            "hacker-news.firebaseio.com": r"/v0/(topstories|item/[0-9]+)\.json",
            "api.github.com": r"/search/repositories",
            "dev.to": r"/api/articles",
        }.get(host)
        if (
            endpoint is None
            or re.fullmatch(endpoint, parsed.path) is None
            or parsed.scheme != "https"
            or parsed.username is not None
            or parsed.port not in {None, 443}
        ):
            raise PolicyViolation("URL is outside the public collection API routes")
        key = f"json:{url}"
        cached = self.cache.get(key)
        if cached is not None:
            if self.metrics is not None:
                self.metrics.record_request("source_json", cached=True)
            return FetchResult(url, host, cached, True, False)
        if self.metrics is not None:
            self.metrics.record_request("source_json", cached=False)
        self.rate_limiter.wait(host)
        try:
            raw = self.transport.get(
                url,
                headers={"User-Agent": self.policy.user_agent, "Accept": "application/json"},
                timeout=self.policy.timeout_seconds,
            )
            if len(raw) > 2_000_000:
                raise ValueError("public JSON response is too large")
            safe = json.dumps(_sanitize_json(json.loads(raw)), ensure_ascii=False)
        except Exception as exc:
            if self.metrics is not None:
                self.metrics.record_failure("source_json", type(exc).__name__)
            raise
        self.cache.put(key, safe)
        if self.metrics is not None:
            self.metrics.record_success("source_json")
        return FetchResult(url, host, safe, False, False)


def _sanitize_json(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_untrusted_text(value)
    if isinstance(value, list):
        return [_sanitize_json(item) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize_json(item) for key, item in value.items()}
    return value
