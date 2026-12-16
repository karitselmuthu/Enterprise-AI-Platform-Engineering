"""Performance and throughput tests validating NFR-001 and NFR-002 on 1,000 requests."""

import math
import time

import pytest
from application.main import create_app
from config.settings import load_settings
from fastapi.testclient import TestClient
from handlers.authentication import issue_jwt


@pytest.mark.performance
def test_1000_request_load_meets_p95_and_throughput_targets(load_jsonl) -> None:
    settings = load_settings(env_overrides={"GATEWAY_RATE_LIMIT_ENABLED": "false"})
    app = create_app(settings=settings)
    rows = [r for r in load_jsonl("synthetic/workload.jsonl") if r["kind"] == "performance"]
    assert len(rows) == 1000

    tokens = {
        role: issue_jwt(
            settings,
            subject=f"perf-{role}",
            tenant_id=tenant,
            role=role,
            scopes=["requests:submit"],
        )
        for role, tenant in (
            ("analyst", "acme-fin"),
            ("engineer", "acme-eng"),
            ("secops", "acme-sec"),
            ("release", "acme-plat"),
        )
    }

    latencies_ms: list[float] = []
    with TestClient(app) as client:
        overall_start = time.perf_counter()
        for row in rows:
            t0 = time.perf_counter()
            resp = client.post(
                "/api/v1/requests",
                headers={"Authorization": f"Bearer {tokens[row['role']]}"},
                json=row["body"],
            )
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            assert resp.status_code == 202
        total_seconds = time.perf_counter() - overall_start

    sorted_lat = sorted(latencies_ms)
    p95 = sorted_lat[math.ceil(0.95 * len(sorted_lat)) - 1]
    throughput_rps = len(rows) / total_seconds

    assert p95 < settings.p95_latency_ms
    assert throughput_rps >= settings.min_throughput_rps
