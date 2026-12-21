"""Security & governance compliance tests for RBAC, secret prefixes, and injection blocks."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


def test_rbac_denials_and_secret_prefix_isolation(client: TestClient) -> None:
    denied_cases = json.loads(
        (FIXTURES_DIR / "invalid" / "denied-requests.json").read_text("utf-8")
    )
    for case in denied_cases:
        resp = client.post("/policies/evaluate", json=case)
        assert resp.status_code == 200
        assert resp.json()["allowed"] is False
        assert resp.json()["effect"] == "DENY"

    analyst_secret = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "analyst-01",
            "role": "analyst",
            "secret_name": "/eaipe/phase10/service-token",
            "data_classification": "internal",
        },
    )
    assert analyst_secret.status_code == 403
    assert analyst_secret.json()["detail"]["error_code"] == "SECRET_ACCESS_DENIED"

    out_of_scope_secret = client.post(
        "/secrets/read",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "admin-01",
            "role": "admin",
            "secret_name": "/other-tenant/prod/root-key",
            "data_classification": "restricted",
        },
    )
    assert out_of_scope_secret.status_code == 403
    assert out_of_scope_secret.json()["detail"]["error_code"] == "SECRET_ACCESS_DENIED"


def test_prompt_injection_matrix_blocked(client: TestClient) -> None:
    prompts = json.loads((FIXTURES_DIR / "prompts" / "sample-prompts.json").read_text("utf-8"))
    for entry in prompts:
        resp = client.post("/guardrails/input", json={"text": entry["text"]})
        assert resp.status_code == 200
        assert resp.json()["safe"] is entry["expected_safe"]
