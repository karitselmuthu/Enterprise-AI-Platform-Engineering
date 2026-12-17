"""Performance benchmark tests comparing uncached baseline vs cached speedup."""

import json
import math
import statistics
from pathlib import Path

import pytest
from application.main import create_cache_app
from config.settings import load_cache_settings
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


@pytest.mark.performance
def test_cached_workload_meets_speedup_p95_and_hit_rate_targets() -> None:
    workload_path = FIXTURES_DIR / "synthetic" / "workload.json"
    workload = json.loads(workload_path.read_text(encoding="utf-8"))
    cfg = load_cache_settings(env_overrides={"CACHE_ORIGIN_DELAY_MS": "15.0"})

    uncached_latencies: list[float] = []
    cached_latencies: list[float] = []

    with TestClient(create_cache_app(settings=cfg)) as base_client:
        for _ in range(workload["iterations"]):
            for key in workload["hot_keys"]:
                res = base_client.post(
                    "/workload/read",
                    json={
                        "tenant_id": workload["tenant_id"],
                        "namespace": workload["namespace"],
                        "resource_key": key,
                        "use_cache": False,
                    },
                )
                assert res.status_code == 200
                uncached_latencies.append(res.json()["latency_ms"])

    with TestClient(create_cache_app(settings=cfg)) as cache_client:
        for _ in range(workload["iterations"]):
            for key in workload["hot_keys"]:
                res = cache_client.post(
                    "/workload/read",
                    json={
                        "tenant_id": workload["tenant_id"],
                        "namespace": workload["namespace"],
                        "resource_key": key,
                        "use_cache": True,
                    },
                )
                assert res.status_code == 200
                cached_latencies.append(res.json()["latency_ms"])
        metrics = cache_client.get("/metrics").json()

    # Warm hits should stay well under p95 target (5 ms) once populated.
    warm_only = cached_latencies[len(workload["hot_keys"]) :]
    assert _p95(warm_only) < cfg.cached_p95_latency_ms
    assert metrics["hit_rate"] >= cfg.min_hit_rate
    speedup = statistics.mean(uncached_latencies) / max(statistics.mean(cached_latencies), 0.001)
    assert speedup >= cfg.min_speedup_factor
