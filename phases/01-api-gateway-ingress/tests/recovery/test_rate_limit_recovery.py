"""Recovery tests verifying automatic throttling recovery on window reset (NFR-006)."""

import pytest
from application.main import create_app
from fastapi.testclient import TestClient
from handlers.rate_limiter import InMemoryRateLimiter


@pytest.mark.recovery
def test_rate_limit_recovers_after_window_resets(
    gateway_settings, make_token, fake_clock
) -> None:
    limiter = InMemoryRateLimiter(requests_per_window=2, window_seconds=10, clock=fake_clock)
    app = create_app(settings=gateway_settings, rate_limiter=limiter)
    token = make_token()
    hdr = {"Authorization": f"Bearer {token}"}
    payload = {
        "tenant_id": "acme-fin",
        "actor_id": "analyst-01",
        "category": "knowledge-query",
        "payload": {"question": "throttle"},
    }

    with TestClient(app) as client:
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 202
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 202
        blocked = client.post("/api/v1/requests", headers=hdr, json=payload)
        assert blocked.status_code == 429

        # Advance deterministic clock past window reset
        fake_clock.advance(10.1)
        recovered = client.post("/api/v1/requests", headers=hdr, json=payload)
        assert recovered.status_code == 202
