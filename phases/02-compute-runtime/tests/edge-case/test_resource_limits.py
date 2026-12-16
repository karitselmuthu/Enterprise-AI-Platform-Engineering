"""Edge-case tests verifying bounded concurrency and memory caps (NFR-003)."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from application.main import create_runtime_app
from config.settings import load_runtime_settings
from fastapi.testclient import TestClient


@pytest.mark.edge_case
def test_concurrency_limit_rejects_excess_without_crashing() -> None:
    settings = load_runtime_settings(env_overrides={"RUNTIME_MAX_CONCURRENT_TASKS": "2"})
    app = create_runtime_app(settings=settings, instance_id="rt-conc")
    payload = {
        "tenant_id": "acme-eng",
        "actor_id": "worker-01",
        "category": "incident-triage",
        "payload": {"severity": "sev2"},
        "simulated_duration_seconds": 0.12,
    }

    with TestClient(app) as client:

        def run_one(_idx: int) -> int:
            return client.post("/tasks/execute", json=payload).status_code

        with ThreadPoolExecutor(max_workers=6) as pool:
            codes = list(pool.map(run_one, range(6)))

    assert codes.count(200) >= 2
    assert codes.count(503) >= 1
    assert app.state.runtime.lifecycle.in_flight == 0


@pytest.mark.edge_case
def test_memory_limit_guard_blocks_before_oom(client, runtime_app) -> None:
    runtime_app.state.runtime.task_runner.simulated_memory_override_mb = 512.0
    resp = client.post(
        "/tasks/execute",
        json={
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "knowledge-query",
            "payload": {},
        },
    )
    assert resp.status_code == 503
    assert resp.json()["error_code"] == "MEMORY_LIMIT_EXCEEDED"
