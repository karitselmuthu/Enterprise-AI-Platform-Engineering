"""Recovery tests verifying backend and authentication restoration."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_backend_and_auth_recovery_restores_traffic(gateway_app, make_token) -> None:
    token = make_token()
    payload = {
        "tenant_id": "acme-fin",
        "actor_id": "analyst-01",
        "category": "knowledge-query",
        "payload": {"question": "recover"},
    }
    container = gateway_app.state.container
    container.backend_router.failover_enabled = False

    hdr = {"Authorization": f"Bearer {token}"}
    with TestClient(gateway_app) as client:
        # 1. Inject backend outage -> 503
        container.primary_backend.available = False
        assert client.get("/ready").status_code == 503
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 503

        # 2. Restore backend -> 200 ready and 202 accepted
        container.primary_backend.available = True
        assert client.get("/ready").status_code == 200
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 202

        # 3. Inject auth outage -> 503, then restore -> 202
        container.authenticator.provider_available = False
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 503
        container.authenticator.provider_available = True
        assert client.post("/api/v1/requests", headers=hdr, json=payload).status_code == 202
