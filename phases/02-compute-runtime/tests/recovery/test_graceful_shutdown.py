"""Recovery tests for SIGTERM graceful shutdown, in-flight draining, and process restart."""

import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.mark.recovery
def test_drain_waits_for_in_flight_task_and_blocks_new_tasks(runtime_app) -> None:
    lifecycle = runtime_app.state.runtime.lifecycle
    shutdown_ctrl = runtime_app.state.runtime.shutdown_controller

    with TestClient(runtime_app) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            inflight_fut = pool.submit(
                client.post,
                "/tasks/execute",
                json={
                    "tenant_id": "acme-fin",
                    "actor_id": "u1",
                    "category": "knowledge-query",
                    "payload": {},
                    "simulated_duration_seconds": 0.15,
                },
            )
            time.sleep(0.03)
            drained = shutdown_ctrl.initiate_shutdown(reason="SIGTERM")
            assert drained is True
            assert inflight_fut.result().status_code == 200

        assert client.get("/ready").status_code == 503
        after_drain = client.post(
            "/tasks/execute",
            json={
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
            },
        )
        assert after_drain.status_code == 503
        assert lifecycle.graceful_shutdown_completed is True


@pytest.mark.recovery
def test_live_subprocess_sigterm_exits_cleanly() -> None:
    phase_dir = Path(__file__).resolve().parents[2]
    root_dir = phase_dir.parents[1]
    env = {
        **os.environ,
        "PYTHONPATH": f"{root_dir}/shared/src:{root_dir}/reference-app/src:{phase_dir}/src",
    }
    script = "\n".join(
        [
            "import time",
            "from application.main import create_runtime_app",
            "app = create_runtime_app()",
            "app.state.runtime.lifecycle.mark_ready()",
            "app.state.runtime.shutdown_controller.install_signal_handlers()",
            "print('READY', flush=True)",
            "while app.state.runtime.lifecycle.state != 'stopped':",
            "    time.sleep(0.02)",
            "done = int(app.state.runtime.lifecycle.graceful_shutdown_completed)",
            "print('STOPPED', done, flush=True)",
        ]
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        assert proc.stdout is not None
        ready_line = proc.stdout.readline().strip()
        if ready_line != "READY":
            err = proc.stderr.read() if proc.stderr else ""
            raise AssertionError(f"Expected READY, got {ready_line!r}; stderr={err}")
        proc.send_signal(signal.SIGTERM)
        out, err = proc.communicate(timeout=5)
        assert proc.returncode == 0, err
        assert "STOPPED 1" in out
    finally:
        if proc.poll() is None:
            proc.kill()
