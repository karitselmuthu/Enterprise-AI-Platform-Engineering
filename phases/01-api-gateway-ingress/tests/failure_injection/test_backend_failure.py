"""Failure injection tests for backend outage (FI-001) and gateway rejections (FI-004/007/008)."""

import pytest
from application.main import create_app
from application.mock_backend import MockBackend
from config.settings import load_settings
from handlers.authentication import issue_jwt


@pytest.mark.failure_injection
def test_fi001_backend_unavailable_returns_controlled_503(make_token) -> None:
    settings = load_settings(env_overrides={"GATEWAY_FAILOVER_ENABLED": "false"})
    primary = MockBackend(name="primary-backend", available=False)
    app = create_app(settings=settings, primary_backend=primary)

    from fastapi.testclient import TestClient

    token = make_token()
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": "acme-fin",
                "actor_id": "analyst-01",
                "category": "knowledge-query",
                "payload": {"question": "test"},
            },
        )
    assert resp.status_code == 503
    body = resp.json()
    assert body["error_code"] == "BACKEND_UNAVAILABLE"
    assert body["retryable"] is True


@pytest.mark.failure_injection
def test_synthetic_failure_matrix_fi001_to_fi008(load_json) -> None:
    scenarios = load_json("synthetic/failures.json")
    assert len(scenarios) == 40

    settings = load_settings(
        env_overrides={
            "GATEWAY_FAILOVER_ENABLED": "false",
            "GATEWAY_RATE_LIMIT_REQUESTS": "1",
            "GATEWAY_BACKEND_TIMEOUT_SECONDS": "0.02",
            "GATEWAY_MAX_PAYLOAD_BYTES": "1024",
        }
    )
    from fastapi.testclient import TestClient

    valid_body = {
        "tenant_id": "acme-fin",
        "actor_id": "analyst-01",
        "category": "knowledge-query",
        "payload": {"question": "ok"},
    }
    valid_token = issue_jwt(settings, "analyst-01", "acme-fin", "analyst", ["requests:submit"])

    auth_hdr = {"Authorization": f"Bearer {valid_token}"}
    for sc in scenarios:
        primary = MockBackend(available=True)
        app = create_app(settings=settings, primary_backend=primary)
        kind = sc["kind"]
        with TestClient(app) as client:
            if kind == "backend_unavailable":
                primary.available = False
                resp = client.post("/api/v1/requests", headers=auth_hdr, json=valid_body)
            elif kind == "backend_timeout":
                primary.artificial_delay_seconds = 0.2
                resp = client.post("/api/v1/requests", headers=auth_hdr, json=valid_body)
            elif kind == "auth_provider_unavailable":
                app.state.container.authenticator.provider_available = False
                resp = client.post("/api/v1/requests", headers=auth_hdr, json=valid_body)
            elif kind == "rate_limit_exceeded":
                client.post("/api/v1/requests", headers=auth_hdr, json=valid_body)
                resp = client.post("/api/v1/requests", headers=auth_hdr, json=valid_body)
            elif kind == "expired_token":
                exp = issue_jwt(
                    settings,
                    "analyst-01",
                    "acme-fin",
                    "analyst",
                    ["requests:submit"],
                    expires_in_seconds=-10,
                )
                resp = client.post(
                    "/api/v1/requests", headers={"Authorization": f"Bearer {exp}"}, json=valid_body
                )
            elif kind == "insufficient_permissions":
                ro = issue_jwt(settings, "analyst-01", "acme-fin", "analyst", ["requests:read"])
                resp = client.post(
                    "/api/v1/requests", headers={"Authorization": f"Bearer {ro}"}, json=valid_body
                )
            elif kind == "malformed_json":
                resp = client.post(
                    "/api/v1/requests",
                    headers={**auth_hdr, "Content-Type": "application/json"},
                    content=b"{bad",
                )
            else:  # oversized_payload
                big = {**valid_body, "payload": {"blob": "x" * 2048}}
                resp = client.post("/api/v1/requests", headers=auth_hdr, json=big)

        assert resp.status_code == sc["expected_status"], f"{sc['id']} ({kind}): {resp.text}"
