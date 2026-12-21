"""Negative validation and error-handling tests for Phase 10 endpoints."""

from fastapi.testclient import TestClient


def test_empty_identity_and_missing_secret_paths_rejected(client: TestClient) -> None:
    empty_actor = client.post(
        "/policies/evaluate",
        json={
            "tenant_id": "acme-fin",
            "actor_id": " ",
            "role": "analyst",
            "action": "evaluate",
            "data_classification": "public",
        },
    )
    assert empty_actor.status_code == 200
    assert empty_actor.json()["allowed"] is False
    assert empty_actor.json()["reason_code"] == "MISSING_IDENTITY"

    missing_secret = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "admin-01",
            "role": "admin",
            "secret_name": "/eaipe/phase10/does-not-exist",
            "data_classification": "restricted",
        },
    )
    assert missing_secret.status_code == 404
    assert missing_secret.json()["detail"]["error_code"] == "SECRET_NOT_FOUND"

    invalid_schema = client.post("/policies/evaluate", json={"tenant_id": "", "role": "analyst"})
    assert invalid_schema.status_code == 422
