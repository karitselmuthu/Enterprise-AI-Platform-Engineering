#!/usr/bin/env bash
set -euo pipefail

PHASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_DIR="$(cd "${PHASE_DIR}/../.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/shared/src:${ROOT_DIR}/reference-app/src:${PHASE_DIR}/src"
cd "${ROOT_DIR}"

uv run python -c '
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from config.settings import load_state_settings
from application.main import create_state_app

with tempfile.TemporaryDirectory() as tmp:
    cfg = load_state_settings(
        env_overrides={
            "STATE_DB_PATH": str(Path(tmp) / "primary.db"),
            "STATE_STANDBY_DB_PATH": str(Path(tmp) / "standby.db"),
        }
    )
    app = create_state_app(cfg)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200

        put_s = client.put(
            "/state/acme-fin/smoke-ckpt",
            headers={"X-Tenant-ID": "acme-fin"},
            json={"data": {"step": "validate"}, "expected_version": 0, "ttl_seconds": 3600},
        )
        assert put_s.status_code == 200, put_s.text
        assert put_s.json()["version"] == 1

        put_m = client.put(
            "/memory/acme-fin/sess-1",
            headers={"X-Tenant-ID": "acme-fin"},
            json={"memory_key": "pref", "memory_type": "preference", "content": {"region": "us-east-1", "token": "smoke-val"}},
        )
        assert put_m.status_code == 200, put_m.text
        assert put_m.json()["content"]["token"] == "[REDACTED]"
        print("Phase 04 smoke test passed: State v1 persisted & Memory redacted cleanly")
'
