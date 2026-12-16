"""Security tests verifying authn/authz datasets, NFR-003, and zero secret leaks (NFR-007)."""

import json

import pytest
from application.main import create_app
from middleware.logging import GatewayLogger


@pytest.mark.security
def test_authentication_synthetic_scenarios(client, gateway_app, make_token, load_json) -> None:
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    scenarios = load_json("synthetic/users.json")
    assert len(scenarios) == 30

    payload = {
        "tenant_id": "acme-fin",
        "actor_id": "analyst-01",
        "category": "knowledge-query",
        "payload": {"question": "auth check"},
    }
    expected_202 = 0
    for sc in scenarios:
        mode = sc["mode"]
        headers: dict[str, str] = {}
        if mode == "valid":
            headers["Authorization"] = f"Bearer {make_token(subject=sc['subject'])}"
            expected_202 += 1
        elif mode == "bad_scheme":
            headers["Authorization"] = "Basic dXNlcjpwYXNz"
        elif mode == "expired":
            headers["Authorization"] = f"Bearer {make_token(expires_in_seconds=-30)}"
        elif mode == "bad_signature":
            headers["Authorization"] = (
                f"Bearer {make_token(secret='invalid-secret-0123456789')}"  # gitleaks:allow
            )
        elif mode == "wrong_issuer":
            headers["Authorization"] = f"Bearer {make_token(issuer='untrusted-issuer')}"

        resp = client.post("/api/v1/requests", headers=headers, json=payload)
        assert resp.status_code == sc["expected_status"], f"{sc['id']}: {resp.text}"

    assert gateway_app.state.container.primary_backend.calls == expected_202


@pytest.mark.security
def test_authorization_synthetic_scenarios(client, gateway_app, make_token, load_json) -> None:
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    scenarios = load_json("synthetic/roles.json")
    assert len(scenarios) == 30

    expected_202 = 0
    for sc in scenarios:
        token = make_token(
            tenant_id=sc["tenant_id"],
            role=sc["role"],
            scopes=sc["scopes"],
        )
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tenant_id": sc["tenant_id"],
                "actor_id": "user-01",
                "category": sc["category"],
                "payload": {},
            },
        )
        assert resp.status_code == sc["expected_status"], f"{sc['id']}: {resp.text}"
        if sc["expected_status"] == 202:
            expected_202 += 1

    assert gateway_app.state.container.primary_backend.calls == expected_202


@pytest.mark.security
def test_metrics_protected_and_logs_redact_secrets(gateway_settings, make_token) -> None:
    captured: list[str] = []
    gw_logger = GatewayLogger(sink=captured.append)
    app = create_app(settings=gateway_settings, logger=gw_logger)

    user_token = make_token(role="analyst", scopes=["requests:submit"])
    with pytest.MonkeyPatch.context():
        from fastapi.testclient import TestClient

        with TestClient(app) as client:
            unauth_metrics = client.get("/metrics")
            forbidden_metrics = client.get(
                "/metrics", headers={"Authorization": f"Bearer {user_token}"}
            )
            assert unauth_metrics.status_code == 401
            assert forbidden_metrics.status_code == 403

            resp = client.post(
                "/api/v1/requests",
                headers={"Authorization": f"Bearer {user_token}"},
                json={
                    "tenant_id": "acme-fin",
                    "actor_id": "analyst-01",
                    "category": "knowledge-query",
                    "payload": {"api_key": "super-secret-value", "question": "safe"},
                },
            )
            assert resp.status_code == 202

    joined_logs = "\n".join(captured)
    assert user_token not in joined_logs
    assert "super-secret-value" not in joined_logs
    for line in captured:
        parsed = json.loads(line)
        assert "correlation_id" in parsed
