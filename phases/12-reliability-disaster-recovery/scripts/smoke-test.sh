#!/usr/bin/env bash
set -euo pipefail
PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"
export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
from fastapi.testclient import TestClient
from application.main import create_reliability_app

with TestClient(create_reliability_app()) as client:
    assert client.get("/health").status_code == 200
    snap = client.post(
        "/dr/snapshots",
        json={"workload_id": "core", "state": {"version": 1}},
    ).json()
    client.post("/dr/probe", json={"region": "primary", "healthy": False})
    fail = client.post("/dr/probe", json={"region": "primary", "healthy": False}).json()
    assert fail["failover_active"] is True and fail["active_region"] == "us-west-2"
    rec = client.post(
        "/dr/recover",
        json={"snapshot_id": snap["snapshot_id"], "restore_primary_health": True},
    ).json()
    assert rec["recovered"] is True and rec["rto_met"] is True and rec["active_region"] == "us-east-1"
    print("Phase 12 smoke test passed: snapshot -> threshold failover -> checksummed recovery")
'
