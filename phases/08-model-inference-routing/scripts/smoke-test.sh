#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_inference_app

app = create_inference_app()
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert len(client.get("/models").json()) == 3

    fast = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "classification",
            "prompt": "Classify priority for gateway 503 alert",
        },
    )
    assert fast.status_code == 200 and fast.json()["routed_model"] == "fast-lite"

    client.post("/providers/toggle", json={"model_id": "reasoning-pro", "fault_mode": "throttled"})
    fb = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "reasoning",
            "prompt": "Analyze regional failover readiness",
        },
    )
    assert fb.status_code == 200
    assert fb.json()["fallback_used"] is True
    assert fb.json()["routed_model"] == "balanced-std"
    assert fb.json()["usage"]["estimated_cost_usd"] > 0

    abstain = client.post(
        "/inference/complete",
        json={
            "tenant_id": "acme-fin",
            "task_class": "rag-qa",
            "prompt": "Explain secret submarine policy",
            "rag_answered": False,
        },
    )
    assert abstain.status_code == 200 and abstain.json()["abstained"] is True
    print("Phase 08 smoke test passed: task routing -> fallback -> grounded abstention")
'
