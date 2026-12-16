"""Unit tests for the configurable in-memory rate limiter."""

import pytest
from handlers.error_handler import RateLimitError
from handlers.rate_limiter import InMemoryRateLimiter


@pytest.mark.unit
def test_rate_limiter_allows_up_to_limit_then_blocks(fake_clock) -> None:
    limiter = InMemoryRateLimiter(requests_per_window=3, window_seconds=10, clock=fake_clock)

    assert limiter.enforce("acme:u1").remaining == 2
    assert limiter.enforce("acme:u1").remaining == 1
    assert limiter.enforce("acme:u1").remaining == 0

    with pytest.raises(RateLimitError) as exc:
        limiter.enforce("acme:u1")
    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "10"


@pytest.mark.unit
def test_rate_limiter_isolates_different_clients(fake_clock) -> None:
    limiter = InMemoryRateLimiter(requests_per_window=1, window_seconds=10, clock=fake_clock)
    assert limiter.enforce("acme:u1").allowed is True
    assert limiter.enforce("acme:u2").allowed is True


@pytest.mark.unit
def test_rate_limiter_disabled_mode_always_allows() -> None:
    limiter = InMemoryRateLimiter(requests_per_window=1, window_seconds=10, enabled=False)
    for _ in range(5):
        assert limiter.enforce("acme:u1").allowed is True
