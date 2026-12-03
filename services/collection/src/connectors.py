"""M4 connectors for permitted public APIs with injectable transports."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import Protocol
from urllib.parse import urlencode

import httpx

from .metrics import CollectionMetrics
from .policy import (
    HostRateLimiter,
    PolicyViolation,
    ResponseCache,
    SourcePolicy,
    sanitize_untrusted_text,
)


class ConnectorError(RuntimeError):
    """Raised when an allowed source cannot be read or parsed."""


class Transport(Protocol):
    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> str: ...


class HttpxTransport:
    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> str:
        response = httpx.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.text


class M5Transport:
    """Route the collector's public JSON requests through the internal M5 boundary."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    @classmethod
    def configured(cls) -> M5Transport | None:
        url = os.getenv("M5_SERVICE_URL", "").strip()
        return cls(url) if url else None

    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> str:
        del headers  # M5 sets its own upstream headers.
        result = self.call("POST", "/source-json", {"url": url}, timeout=max(12.0, timeout))
        text = result.get("text")
        if not isinstance(text, str):
            raise ConnectorError("M5 returned invalid JSON fetch data")
        return text

    def call(
        self,
        method: str,
        path: str,
        payload: dict[str, str] | None = None,
        *,
        timeout: float = 12.0,
    ) -> dict[str, object]:
        try:
            response = httpx.request(
                method, self.base_url + path, json=payload, timeout=timeout, trust_env=False
            )
            if response.status_code == 403:
                raise PolicyViolation("M5 denied the public source request")
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict):
                return data
        except (httpx.HTTPError, ValueError) as exc:
            if isinstance(exc, PolicyViolation):
                raise
            raise ConnectorError("M5 source gateway unavailable") from exc
        raise ConnectorError("M5 returned an invalid response")


@dataclass(frozen=True)
class SourceItem:
    source: str
    external_id: str
    title: str
    summary: str
    url: str
    text: str
    published_at: datetime | None = None
    niche_tags: tuple[str, ...] = ()


class BaseConnector:
    source_name: str

    def __init__(
        self,
        *,
        policy: SourcePolicy,
        transport: Transport | None = None,
        cache: ResponseCache | None = None,
        metrics: CollectionMetrics | None = None,
        sleep: Callable[[float], None] = time.sleep,
        deadline: float | None = None,
    ) -> None:
        self.policy = policy
        self.transport = transport or HttpxTransport()
        self.cache = cache or ResponseCache()
        self.metrics = metrics
        self.rate_limiter = HostRateLimiter(policy.min_interval_seconds)
        self.sleep = sleep
        self.deadline = deadline

    def _get_json(self, url: str) -> object:
        host = self.policy.validate_url(url)
        cached = self.cache.get(url)
        if self.metrics is not None:
            self.metrics.record_request(self.source_name, cached=cached is not None)
        if cached is None:
            self._wait_for_slot(host)
            text: str | None = None
            for attempt in range(self.policy.max_attempts):
                self._ensure_deadline()
                try:
                    text = self.transport.get(
                        url,
                        headers={
                            "User-Agent": self.policy.user_agent,
                            "Accept": "application/json",
                        },
                        timeout=self.policy.timeout_seconds,
                    )
                    break
                except (httpx.HTTPError, OSError, TimeoutError) as exc:
                    if self.metrics is not None:
                        self.metrics.record_failure(self.source_name, type(exc).__name__)
                    if attempt + 1 == self.policy.max_attempts:
                        raise
                    self._sleep(self.policy.backoff_seconds * (2**attempt))
            if text is None:
                raise ConnectorError(f"source transport returned no response: {url}")
            self.cache.put(url, text)
            if self.metrics is not None:
                self.metrics.record_success(self.source_name)
        else:
            text = cached
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ConnectorError(f"source returned invalid JSON: {url}") from exc

    def _ensure_deadline(self) -> None:
        if self.deadline is not None and monotonic() >= self.deadline:
            raise TimeoutError("collection runtime deadline exceeded")

    def _sleep(self, seconds: float) -> None:
        if self.deadline is None:
            self.sleep(seconds)
            return
        remaining = self.deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError("collection runtime deadline exceeded")
        self.sleep(min(seconds, remaining))

    def _wait_for_slot(self, host: str) -> None:
        self._ensure_deadline()
        self.rate_limiter.wait(host, sleep_fn=self._sleep)
        self._ensure_deadline()


class HackerNewsConnector(BaseConnector):
    source_name = "hacker_news"
    base_url = "https://hacker-news.firebaseio.com/v0"

    def fetch_top(self, *, limit: int = 10) -> list[SourceItem]:
        story_ids = self._get_json(f"{self.base_url}/topstories.json")
        if not isinstance(story_ids, list):
            raise ConnectorError("Hacker News topstories response was not a list")
        items: list[SourceItem] = []
        for story_id in story_ids[:limit]:
            raw = self._get_json(f"{self.base_url}/item/{story_id}.json")
            if not isinstance(raw, dict) or not raw.get("url"):
                continue
            text = sanitize_untrusted_text(str(raw.get("text") or raw.get("title") or ""))
            items.append(
                SourceItem(
                    source=self.source_name,
                    external_id=str(raw.get("id", story_id)),
                    title=str(raw.get("title", "Untitled")),
                    summary=text[:500],
                    url=str(raw["url"]),
                    text=text,
                    published_at=_unix_timestamp(raw.get("time")),
                )
            )
        return items


class GitHubConnector(BaseConnector):
    source_name = "github"
    endpoint = "https://api.github.com/search/repositories"

    def search_repositories(self, query: str, *, limit: int = 10) -> list[SourceItem]:
        url = f"{self.endpoint}?{urlencode({'q': query})}"
        raw = self._get_json(url)
        if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
            raise ConnectorError("GitHub search response was not an item list")
        items: list[SourceItem] = []
        for item in raw["items"][:limit]:
            if not isinstance(item, dict) or not item.get("html_url"):
                continue
            text = sanitize_untrusted_text(str(item.get("description") or item.get("name") or ""))
            items.append(
                SourceItem(
                    source=self.source_name,
                    external_id=str(item.get("id", item.get("full_name", ""))),
                    title=str(item.get("full_name", item.get("name", "Untitled"))),
                    summary=text[:500],
                    url=str(item["html_url"]),
                    text=text,
                    published_at=_iso_timestamp(item.get("created_at")),
                )
            )
        return items


class DevToConnector(BaseConnector):
    source_name = "dev_to"
    endpoint = "https://dev.to/api/articles"

    def fetch_articles(self, *, tag: str, limit: int = 10) -> list[SourceItem]:
        url = f"{self.endpoint}?{urlencode({'tag': tag, 'per_page': limit})}"
        raw = self._get_json(url)
        if not isinstance(raw, list):
            raise ConnectorError("Dev.to response was not an article list")
        items: list[SourceItem] = []
        for item in raw[:limit]:
            if not isinstance(item, dict) or not item.get("url"):
                continue
            text = sanitize_untrusted_text(str(item.get("description") or item.get("title") or ""))
            items.append(
                SourceItem(
                    source=self.source_name,
                    external_id=str(item.get("id", item["url"])),
                    title=str(item.get("title", "Untitled")),
                    summary=text[:500],
                    url=str(item["url"]),
                    text=text,
                    published_at=_iso_timestamp(item.get("published_at")),
                )
            )
        return items


def _unix_timestamp(value: object) -> datetime | None:
    if not isinstance(value, int | float):
        return None
    return datetime.fromtimestamp(value, UTC)


def _iso_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
