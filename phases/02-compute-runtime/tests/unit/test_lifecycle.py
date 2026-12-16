"""Unit tests for RuntimeLifecycle state machine and in-flight tracking."""

import pytest
from application.lifecycle import RuntimeLifecycle
from handlers.telemetry import RuntimeTelemetry


@pytest.mark.unit
def test_lifecycle_transitions_and_probes() -> None:
    telemetry = RuntimeTelemetry(instance_id="rt-u1", sink=lambda _line: None)
    lifecycle = RuntimeLifecycle(instance_id="rt-u1", telemetry=telemetry)

    assert lifecycle.state == "starting"
    assert lifecycle.liveness().healthy is True
    assert lifecycle.readiness().ready is False
    assert lifecycle.try_acquire_task()[0] is False

    lifecycle.mark_ready()
    assert lifecycle.readiness().ready is True
    assert lifecycle.try_acquire_task()[0] is True
    assert lifecycle.in_flight == 1

    lifecycle.begin_drain("SIGTERM")
    assert lifecycle.readiness().ready is False
    assert lifecycle.liveness().healthy is True
    assert lifecycle.try_acquire_task()[0] is False

    lifecycle.release_task(succeeded=True)
    assert lifecycle.wait_until_drained(1.0) is True
    lifecycle.mark_stopped(graceful=True)
    assert lifecycle.liveness().healthy is False
    assert lifecycle.graceful_shutdown_completed is True


@pytest.mark.unit
def test_unhealthy_state_fails_both_liveness_and_readiness() -> None:
    telemetry = RuntimeTelemetry(instance_id="rt-u2", sink=lambda _line: None)
    lifecycle = RuntimeLifecycle(instance_id="rt-u2", telemetry=telemetry)
    lifecycle.mark_ready()
    lifecycle.mark_unhealthy("corrupted_worker")
    assert lifecycle.liveness().healthy is False
    assert lifecycle.readiness().ready is False
