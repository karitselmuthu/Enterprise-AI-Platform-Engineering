"""Boundary tests verifying all 50 boundary fixtures and payload-size edges."""

import json

import pytest


@pytest.mark.edge_case
def test_boundary_fixtures(client, gateway_app, make_token, load_jsonl) -> None:
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    rows = load_jsonl("boundary/requests.jsonl")
    assert len(rows) == 50

    for row in rows:
        body = row["body"]
        token = make_token(
            subject=body["actor_id"],
            tenant_id=body["tenant_id"],
            role="analyst",
        )
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json=body,
        )
        assert resp.status_code == row["expected_status"], f"{row['id']}: {resp.text}"


@pytest.mark.edge_case
def test_exact_max_payload_bytes_accepted_and_one_byte_over_rejected(
    client, gateway_app, make_token
) -> None:
    limit = gateway_app.state.container.settings.max_payload_bytes
    token = make_token()

    base = {
        "request_id": "edge-size",
        "tenant_id": "acme-fin",
        "actor_id": "analyst-01",
        "category": "knowledge-query",
        "payload": {"blob": ""},
    }
    overhead = len(json.dumps(base).encode("utf-8"))
    exact_blob = "a" * (limit - overhead)
    base["payload"]["blob"] = exact_blob
    raw_exact = json.dumps(base).encode("utf-8")
    assert len(raw_exact) == limit

    ok_resp = client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        content=raw_exact,
    )
    assert ok_resp.status_code == 202

    base["payload"]["blob"] = exact_blob + "b"
    raw_over = json.dumps(base).encode("utf-8")
    assert len(raw_over) == limit + 1
    over_resp = client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        content=raw_over,
    )
    assert over_resp.status_code == 413
