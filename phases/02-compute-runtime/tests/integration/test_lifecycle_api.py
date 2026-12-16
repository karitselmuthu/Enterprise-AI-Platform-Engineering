"""Integration tests for startup timing, probes, task execution, and diagnostics."""

import math
import time

import pytest
from application.main import create_runtime_app
from config.settings import load_runtime_settings
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_startup_probes_and_valid_tasks_execute(load_jsonl) -> None:
    settings = load_runtime_settings()
    t0 = time.perf_counter()
    app = create_runtime_app(settings=settings, instance_id="rt-int-01")
    tasks = load_jsonl("valid/tasks.jsonl")
    assert len(tasks) == 4

    latencies_ms: list[float] = []
    with TestClient(app) as client:
        startup_ms = (time.perf_counter() - t0) * 1000.0
        assert startup_ms < settings.max_startup_ms

        assert client.get("/").status_code == 200
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        for task in tasks:
            t_req = time.perf_counter()
            resp = client.post("/tasks/execute", json=task)
            latencies_ms.append((time.perf_counter() - t_req) * 1000.0)
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "completed"
            assert body["instance_id"] == "rt-int-01"

        status = client.get("/runtime/status").json()
        assert status["completed_tasks"] == 4
        assert status["in_flight_tasks"] == 0
        assert status["rss_memory_mb"] > 0

    latencies_ms.sort()
    p95 = latencies_ms[math.ceil(0.95 * len(latencies_ms)) - 1]
    assert p95 < settings.p95_task_latency_ms


@pytest.mark.integration
def test_unready_startup_state_returns_503_on_ready_and_execute(runtime_settings) -> None:
    app = create_runtime_app(settings=runtime_settings, auto_ready=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        res = client.post(
            "/tasks/execute",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
            },
        )
        assert res.status_code == 503
        assert res.json()["error_code"] == "RUNTIME_NOT_READY"
