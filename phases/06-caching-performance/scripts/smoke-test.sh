#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_cache_app

app = create_cache_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200

    baseline = client.post(
        "/workload/read",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "use_cache": False,
        },
    )
    assert baseline.status_code == 200, baseline.text
    assert baseline.json()["cache_hit"] is False

    miss = client.post(
        "/workload/read",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "use_cache": True,
        },
    )
    assert miss.status_code == 200, miss.text
    assert miss.json()["cache_hit"] is False

    hit = client.post(
        "/workload/read",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "use_cache": True,
        },
    )
    assert hit.status_code == 200, hit.text
    assert hit.json()["cache_hit"] is True

    upd = client.put(
        "/workload/origin",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "value": {"tier": "gold-v2", "max_latency_ms": 150},
            "skip_invalidation": False,
        },
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["cache_invalidated"] is True

    refreshed = client.post(
        "/workload/read",
        json={
            "tenant_id": "acme-fin",
            "namespace": "policy",
            "resource_key": "sla-tier-gold",
            "use_cache": True,
        },
    )
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["cache_hit"] is False
    assert refreshed.json()["origin_version"] == 2
    assert client.get("/metrics").json()["hits"] == 1
    print("Phase 06 smoke test passed: baseline -> miss -> hit -> invalidation -> refreshed v2")
'
