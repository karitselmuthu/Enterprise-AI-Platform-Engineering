"""Negative test suite verifying all 50 invalid fixtures and malformed HTTP inputs."""

import pytest


@pytest.mark.negative
def test_invalid_fixtures_all_rejected_with_error_envelope(
    client, gateway_app, make_token, load_jsonl
) -> None:
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    token = make_token(role="analyst", tenant_id="acme-fin")
    rows = load_jsonl("invalid/requests.jsonl")
    assert len(rows) == 50

    for row in rows:
        raw = row["body"]
        if isinstance(raw, str):
            resp = client.post(
                "/api/v1/requests",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                content=raw,
            )
        else:
            resp = client.post(
                "/api/v1/requests",
                headers={"Authorization": f"Bearer {token}"},
                json=raw,
            )
        assert resp.status_code == row["expected_status"], f"{row['id']}: {resp.text}"
        err = resp.json()
        assert "error_code" in err
        assert "correlation_id" in err

    assert gateway_app.state.container.primary_backend.calls == 0


@pytest.mark.negative
def test_empty_body_and_wrong_content_type_rejected(client, make_token) -> None:
    token = make_token()
    empty_resp = client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        content=b"",
    )
    assert empty_resp.status_code == 400

    wrong_ct = client.post(
        "/api/v1/requests",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "text/plain"},
        content=b"hello",
    )
    assert wrong_ct.status_code == 415
