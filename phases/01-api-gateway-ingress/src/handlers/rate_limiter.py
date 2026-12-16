"""Thread-safe in-memory rate limiter with automatic window reset recovery."""

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock

from handlers.error_handler import RateLimitError


@dataclass(frozen=True)
class RateLimitDecision:
    """Outcome of a single rate-limit evaluation."""

    allowed: bool
    remaining: int
    retry_after_seconds: int


class InMemoryRateLimiter:
    """Fixed-window per-key rate limiter with injectable clock for deterministic tests."""

    def __init__(
        self,
        requests_per_window: int,
        window_seconds: int,
        enabled: bool = True,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
        self.enabled = enabled
        self._clock = clock
        self._lock = Lock()
        # key -> (window_start_ts, count)
        self._buckets: dict[str, tuple[float, int]] = {}

    def check(self, key: str) -> RateLimitDecision:
        """Evaluate and consume one quota unit for key, or return retry-after."""
        if not self.enabled:
            return RateLimitDecision(
                allowed=True, remaining=self.requests_per_window, retry_after_seconds=0
            )

        now = self._clock()
        with self._lock:
            window_start, count = self._buckets.get(key, (now, 0))
            elapsed = now - window_start
            if elapsed >= self.window_seconds:
                window_start = now
                count = 0
                elapsed = 0.0

            if count >= self.requests_per_window:
                retry_after = max(1, math.ceil(self.window_seconds - elapsed))
                return RateLimitDecision(
                    allowed=False, remaining=0, retry_after_seconds=retry_after
                )

            count += 1
            self._buckets[key] = (window_start, count)
            remaining = max(0, self.requests_per_window - count)
            return RateLimitDecision(allowed=True, remaining=remaining, retry_after_seconds=0)

    def enforce(self, key: str) -> RateLimitDecision:
        """Raise RateLimitError (HTTP 429) if the caller exceeded the window limit."""
        decision = self.check(key)
        if not decision.allowed:
            raise RateLimitError(decision.retry_after_seconds)
        return decision

    def reset(self) -> None:
        """Clear all active throttling buckets."""
        with self._lock:
            self._buckets.clear()
