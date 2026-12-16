"""Thread-safe in-memory operational metrics registry."""

import math
from collections import Counter
from threading import Lock

from application.models import MetricsSnapshot


class MetricsRegistry:
    """Collect request counts, status codes, errors, and latency percentiles."""

    def __init__(self, max_samples: int = 2000) -> None:
        self._lock = Lock()
        self._total = 0
        self._status_counts: Counter[str] = Counter()
        self._route_counts: Counter[str] = Counter()
        self._error_counts: Counter[str] = Counter()
        self._latencies_ms: list[float] = []
        self._max_samples = max_samples

    def record(
        self,
        route: str,
        status_code: int,
        latency_ms: float,
        error_code: str | None = None,
    ) -> None:
        """Record a completed request observation."""
        with self._lock:
            self._total += 1
            self._status_counts[str(status_code)] += 1
            self._route_counts[route] += 1
            if error_code:
                self._error_counts[error_code] += 1
            if len(self._latencies_ms) >= self._max_samples:
                self._latencies_ms.pop(0)
            self._latencies_ms.append(round(latency_ms, 3))

    def snapshot(self) -> MetricsSnapshot:
        """Compute current summary metrics and percentiles."""
        with self._lock:
            sorted_lat = sorted(self._latencies_ms)
            return MetricsSnapshot(
                total_requests=self._total,
                status_counts=dict(self._status_counts),
                route_counts=dict(self._route_counts),
                error_counts=dict(self._error_counts),
                p50_latency_ms=_percentile(sorted_lat, 50),
                p95_latency_ms=_percentile(sorted_lat, 95),
                p99_latency_ms=_percentile(sorted_lat, 99),
            )


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Calculate linear-interpolated percentile for sorted latencies."""
    if not sorted_values:
        return 0.0
    rank = max(0, math.ceil((pct / 100.0) * len(sorted_values)) - 1)
    return round(sorted_values[rank], 3)
