"""Thread-safe process lifecycle state machine and in-flight task tracker."""

import time
from threading import Condition, Lock

from handlers.telemetry import RuntimeTelemetry

from application.models import LifecycleState, ProbeStatus


class RuntimeLifecycle:
    """Manages starting -> ready -> draining -> stopped / unhealthy transitions."""

    def __init__(self, instance_id: str, telemetry: RuntimeTelemetry) -> None:
        self.instance_id = instance_id
        self._telemetry = telemetry
        self._lock = Lock()
        self._drained_cond = Condition(self._lock)
        self._state: LifecycleState = "starting"
        self._reason: str = "initializing"
        self._started_at = time.monotonic()
        self._in_flight = 0
        self._completed = 0
        self._rejected = 0
        self._failed = 0
        self.graceful_shutdown_completed = False

    @property
    def state(self) -> LifecycleState:
        with self._lock:
            return self._state

    @property
    def in_flight(self) -> int:
        with self._lock:
            return self._in_flight

    @property
    def uptime_seconds(self) -> float:
        return round(time.monotonic() - self._started_at, 3)

    def mark_ready(self) -> None:
        with self._lock:
            self._state = "ready"
            self._reason = "ok"
        self._telemetry.emit("INFO", "runtime_ready")

    def mark_unhealthy(self, reason: str = "injected_liveness_fault") -> None:
        with self._lock:
            self._state = "unhealthy"
            self._reason = reason
        self._telemetry.emit("ERROR", "runtime_unhealthy", reason=reason)

    def begin_drain(self, reason: str = "shutdown_signal") -> None:
        with self._lock:
            if self._state not in {"draining", "stopped"}:
                self._state = "draining"
                self._reason = reason
                in_flight = self._in_flight
            else:
                in_flight = self._in_flight
        self._telemetry.emit("WARNING", "runtime_draining", reason=reason, in_flight=in_flight)

    def mark_stopped(self, graceful: bool = True) -> None:
        with self._lock:
            self._state = "stopped"
            self._reason = "stopped"
            self.graceful_shutdown_completed = graceful
        self._telemetry.emit("INFO", "runtime_stopped", graceful=graceful)

    def try_acquire_task(self) -> tuple[bool, str]:
        """Allow a task to enter execution only when lifecycle state is ready."""
        with self._lock:
            if self._state != "ready":
                self._rejected += 1
                return False, f"runtime state is '{self._state}'"
            self._in_flight += 1
            return True, "ok"

    def release_task(self, succeeded: bool = True) -> None:
        """Decrement in-flight count and notify any waiting shutdown drainer."""
        with self._drained_cond:
            self._in_flight = max(0, self._in_flight - 1)
            if succeeded:
                self._completed += 1
            else:
                self._failed += 1
            if self._in_flight == 0:
                self._drained_cond.notify_all()

    def record_rejection(self) -> None:
        with self._lock:
            self._rejected += 1

    def wait_until_drained(self, timeout_seconds: float) -> bool:
        """Block until in-flight tasks hit zero or timeout expires."""
        deadline = time.monotonic() + timeout_seconds
        with self._drained_cond:
            while self._in_flight > 0:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._drained_cond.wait(timeout=remaining)
            return True

    def liveness(self) -> ProbeStatus:
        with self._lock:
            healthy = self._state not in {"unhealthy", "stopped"}
            return ProbeStatus(
                service="02-compute-runtime",
                instance_id=self.instance_id,
                state=self._state,
                healthy=healthy,
                ready=self._state == "ready",
                reason=self._reason,
            )

    def readiness(self) -> ProbeStatus:
        with self._lock:
            ready = self._state == "ready"
            healthy = self._state not in {"unhealthy", "stopped"}
            return ProbeStatus(
                service="02-compute-runtime",
                instance_id=self.instance_id,
                state=self._state,
                healthy=healthy,
                ready=ready,
                reason=self._reason,
            )

    def counts(self) -> tuple[int, int, int, int]:
        with self._lock:
            return self._in_flight, self._completed, self._rejected, self._failed
