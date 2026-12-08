"""Bound public write and authentication traffic without throttling live readback."""

from collections.abc import Callable
from math import ceil
from time import monotonic


class WriteRateLimit:
    def __init__(
        self,
        *,
        auth_limit: int = 12,
        write_limit: int = 30,
        window_seconds: int = 60,
        max_peers: int = 4096,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if min(auth_limit, write_limit, window_seconds, max_peers) < 1:
            raise ValueError("gateway rate limits and window must be positive")
        self.auth_limit = auth_limit
        self.write_limit = write_limit
        self.window_seconds = window_seconds
        self.max_peers = max_peers
        self.clock = clock
        self._window = -1
        self._counts: dict[tuple[str, bool], int] = {}

    def retry_after(self, peer: str, *, auth: bool) -> int | None:
        # Runs on the gateway event loop. The read/update pair does not await.
        now = self.clock()
        window = int(now // self.window_seconds)
        if self._window != window:
            self._window = window
            self._counts.clear()
        key = peer, auth
        limit = self.auth_limit if auth else self.write_limit
        count = self._counts.get(key, 0)
        if count >= limit or (count == 0 and len(self._counts) >= self.max_peers):
            return max(1, ceil((window + 1) * self.window_seconds - now))
        self._counts[key] = count + 1
        return None
