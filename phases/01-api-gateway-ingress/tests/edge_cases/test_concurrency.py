"""Concurrency tests exercising 100 concurrent synthetic workload requests."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from application.main import create_app
from config.settings import load_settings
from fastapi.testclient import TestClient
from handlers.authentication import issue_jwt


@pytest.mark.edge_case
def test_concurrent_burst_enforces_rate_limits_safely(load_jsonl) -> None:
    settings = load_settings(env_overrides={"GATEWAY_RATE_LIMIT_REQUESTS": "60"})
    app = create_app(settings=settings)
    rows = [r for r in load_jsonl("synthetic/workload.jsonl") if r["kind"] == "concurrent"]
    assert len(rows) == 100

    # All 100 concurrent calls use one shared identity so 60 pass and 40 are throttled (FI-009)
    shared_token = issue_jwt(
        settings,
        subject="burst-worker",
        tenant_id="acme-eng",
        role="engineer",
        scopes=["requests:submit"],
    )

    with TestClient(app) as client:
        def send_one(row: dict) -> int:
            resp = client.post(
                "/api/v1/requests",
                headers={"Authorization": f"Bearer {shared_token}"},
                json=row["body"],
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=10) as pool:
            statuses = list(pool.map(send_one, rows))

    assert statuses.count(202) == 60
    assert statuses.count(429) == 40
    assert app.state.container.primary_backend.calls == 60
