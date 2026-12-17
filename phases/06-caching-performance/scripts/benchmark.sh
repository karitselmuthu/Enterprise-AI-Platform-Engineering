#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
import json
import math
import statistics
import time
from fastapi.testclient import TestClient
from application.main import create_cache_app

def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(p * len(ordered)) - 1))
    return ordered[idx]

keys = [f"hot-policy-{i}" for i in range(4)]
iterations = 10  # 40 uncached reads vs 40 cached reads

uncached_latencies: list[float] = []
cached_latencies: list[float] = []

app_uncached = create_cache_app()
with TestClient(app_uncached) as client:
    t0 = time.perf_counter()
    for _ in range(iterations):
        for key in keys:
            t_req = time.perf_counter()
            res = client.post(
                "/workload/read",
                json={
                    "tenant_id": "bench-tenant",
                    "namespace": "policy",
                    "resource_key": key,
                    "use_cache": False,
                },
            )
            assert res.status_code == 200
            uncached_latencies.append((time.perf_counter() - t_req) * 1000.0)
    uncached_wall_ms = (time.perf_counter() - t0) * 1000.0
    uncached_metrics = client.get("/metrics").json()

app_cached = create_cache_app()
with TestClient(app_cached) as client:
    t0 = time.perf_counter()
    for _ in range(iterations):
        for key in keys:
            t_req = time.perf_counter()
            res = client.post(
                "/workload/read",
                json={
                    "tenant_id": "bench-tenant",
                    "namespace": "policy",
                    "resource_key": key,
                    "use_cache": True,
                },
            )
            assert res.status_code == 200
            cached_latencies.append((time.perf_counter() - t_req) * 1000.0)
    cached_wall_ms = (time.perf_counter() - t0) * 1000.0
    cached_metrics = client.get("/metrics").json()

uncached_p95 = round(percentile(uncached_latencies, 0.95), 3)
cached_p95 = round(percentile(cached_latencies, 0.95), 3)
uncached_mean = round(statistics.mean(uncached_latencies), 3)
cached_mean = round(statistics.mean(cached_latencies), 3)
speedup = round(uncached_mean / max(cached_mean, 0.001), 2)

summary = {
    "requests_per_run": len(uncached_latencies),
    "distinct_hot_keys": len(keys),
    "uncached": {
        "mean_ms": uncached_mean,
        "p95_ms": uncached_p95,
        "wall_ms": round(uncached_wall_ms, 2),
        "origin_calls": uncached_metrics["origin_calls"],
        "hit_rate": uncached_metrics["hit_rate"],
    },
    "cached": {
        "mean_ms": cached_mean,
        "p95_ms": cached_p95,
        "wall_ms": round(cached_wall_ms, 2),
        "origin_calls": cached_metrics["origin_calls"],
        "hits": cached_metrics["hits"],
        "misses": cached_metrics["misses"],
        "hit_rate": cached_metrics["hit_rate"],
    },
    "speedup_factor_mean": speedup,
    "origin_call_reduction_pct": round(
        (1.0 - cached_metrics["origin_calls"] / uncached_metrics["origin_calls"]) * 100.0, 2
    ),
}
print(json.dumps(summary, indent=2))
'
