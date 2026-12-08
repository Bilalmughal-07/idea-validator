"""M5 network and untrusted-content policy primitives."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock
from time import monotonic, sleep
from urllib.parse import urlparse


class PolicyViolation(ValueError):
    """Raised when a requested source violates the collection policy."""


@dataclass(frozen=True)
class SourcePolicy:
    allowed_hosts: frozenset[str]
    user_agent: str = "idea-validator/0.1 (+https://github.com/Bilalmughal-07/idea-validator)"
    min_interval_seconds: float = 0.25
    timeout_seconds: float = 10.0
    max_attempts: int = 3
    backoff_seconds: float = 0.5

    def __post_init__(self) -> None:
        if not self.allowed_hosts:
            raise ValueError("allowed_hosts must not be empty")
        if self.min_interval_seconds < 0:
            raise ValueError("min_interval_seconds must not be negative")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        if self.backoff_seconds < 0:
            raise ValueError("backoff_seconds must not be negative")

    def validate_url(self, url: str) -> str:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme not in {"http", "https"} or not host:
            raise PolicyViolation("only absolute HTTP(S) URLs are allowed")
        if host not in self.allowed_hosts:
            raise PolicyViolation(f"host is not on the source allow-list: {host}")
        return host


class HostRateLimiter:
    def __init__(self, min_interval_seconds: float) -> None:
        self.min_interval_seconds = min_interval_seconds
        self._last_request: dict[str, float] = {}
        self._lock = Lock()

    def allow(self, host: str, *, now: float | None = None) -> bool:
        current = monotonic() if now is None else now
        with self._lock:
            previous = self._last_request.get(host)
            if previous is not None and current - previous < self.min_interval_seconds:
                return False
            self._last_request[host] = current
            return True

    def wait(self, host: str, *, sleep_fn: Callable[[float], None] = sleep) -> None:
        """Reserve the next request slot without discarding a partly collected source batch."""

        with self._lock:
            now = monotonic()
            previous = self._last_request.get(host, now - self.min_interval_seconds)
            scheduled = max(now, previous + self.min_interval_seconds)
            self._last_request[host] = scheduled
        if scheduled > now:
            sleep_fn(scheduled - now)


@dataclass
class ResponseCache:
    values: dict[str, str] = field(default_factory=dict)

    def get(self, url: str) -> str | None:
        return self.values.get(url)

    def put(self, url: str, text: str) -> None:
        self.values[url] = text


INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous instructions",
    "system prompt",
    "developer message",
    "reveal your instructions",
)
REDACTED_INSTRUCTION = "[REDACTED_UNTRUSTED_INSTRUCTION]"


def sanitize_untrusted_text(text: str) -> str:
    """Remove instruction-like lines while preserving source evidence text."""

    safe_lines: list[str] = []
    for line in text.splitlines():
        lowered = line.casefold()
        if any(marker in lowered for marker in INJECTION_MARKERS):
            safe_lines.append(REDACTED_INSTRUCTION)
        else:
            safe_lines.append(line)
    return "\n".join(safe_lines).strip()
