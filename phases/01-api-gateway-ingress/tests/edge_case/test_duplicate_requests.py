"""Duplicate request tests verifying Phase 01 stateless pass-through behavior."""

import pytest


@pytest.mark.edge_case
def test_duplicate_requests_receive_unique_correlation_ids(
    client, gateway_app, make_token, load_jsonl
) -> None:
    gateway_app.state.container.rate_limiter.requests_per_window = 500
    rows = [r for r in load_jsonl("synthetic/workload.jsonl") if r["kind"] == "duplicate"]
    assert len(rows) == 50

    token = make_token(subject="dup-user", tenant_id="acme-fin", role="analyst")
    corr_ids = set()
    for row in rows:
        resp = client.post(
            "/api/v1/requests",
            headers={"Authorization": f"Bearer {token}"},
            json=row["body"],
        )
        assert resp.status_code == 202
        corr_ids.add(resp.headers["X-Correlation-ID"])

    # Phase 01 does not deduplicate business outcomes (Phase 05 responsibility),
    # while assigning a unique correlation ID per HTTP attempt.
    assert len(corr_ids) == 50
