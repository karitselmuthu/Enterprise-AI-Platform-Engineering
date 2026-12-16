"""Bounded concurrent task runner wrapping reference-app execution."""

import time
from threading import BoundedSemaphore

from application.lifecycle import RuntimeLifecycle
from application.models import TaskRequest, TaskResult
from config.settings import RuntimeSettings
from platform_shared import ServiceRequest
from reference_app import handle_service_request

from handlers.telemetry import RuntimeTelemetry, get_rss_memory_mb


class RuntimeErrorStatus(Exception):
    """Typed runtime execution error carrying HTTP status code and error_code."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class TaskRunner:
    """Executes tasks under strict concurrency, memory, and timeout bounds."""

    def __init__(
        self,
        settings: RuntimeSettings,
        lifecycle: RuntimeLifecycle,
        telemetry: RuntimeTelemetry,
    ) -> None:
        self._settings = settings
        self._lifecycle = lifecycle
        self._telemetry = telemetry
        self._semaphore = BoundedSemaphore(settings.max_concurrent_tasks)
        self.simulated_memory_override_mb: float | None = None

    def execute(self, task: TaskRequest) -> TaskResult:
        """Execute a single TaskRequest if ready, within concurrency, and within memory cap."""
        current_mem = (
            self.simulated_memory_override_mb
            if self.simulated_memory_override_mb is not None
            else get_rss_memory_mb()
        )
        if current_mem > self._settings.memory_limit_mb:
            self._lifecycle.record_rejection()
            raise RuntimeErrorStatus(
                503,
                "MEMORY_LIMIT_EXCEEDED",
                f"Process RSS {current_mem}MB exceeds cap {self._settings.memory_limit_mb}MB",
            )

        entered, reason = self._lifecycle.try_acquire_task()
        if not entered:
            raise RuntimeErrorStatus(503, "RUNTIME_NOT_READY", f"Task rejected: {reason}")

        acquired = self._semaphore.acquire(blocking=False)
        if not acquired:
            self._lifecycle.release_task(succeeded=False)
            self._lifecycle.record_rejection()
            raise RuntimeErrorStatus(
                503,
                "CONCURRENCY_LIMIT_EXCEEDED",
                f"Max concurrent tasks ({self._settings.max_concurrent_tasks}) reached",
            )

        start = time.perf_counter()
        succeeded = False
        try:
            if task.simulated_duration_seconds > self._settings.task_timeout_seconds:
                time.sleep(min(self._settings.task_timeout_seconds, 0.05))
                raise RuntimeErrorStatus(
                    504,
                    "TASK_TIMEOUT",
                    f"Task exceeded timeout ({self._settings.task_timeout_seconds}s)",
                )

            if task.simulated_duration_seconds > 0:
                time.sleep(task.simulated_duration_seconds)

            req = ServiceRequest(
                request_id=task.task_id,
                tenant_id=task.tenant_id,
                actor_id=task.actor_id,
                category=task.category,
                payload=task.payload,
            )
            ref_resp = handle_service_request(req)
            duration_ms = round((time.perf_counter() - start) * 1000.0, 3)
            succeeded = True
            self._telemetry.emit(
                "INFO",
                "task_completed",
                task_id=task.task_id,
                category=task.category,
                duration_ms=duration_ms,
            )
            return TaskResult(
                task_id=task.task_id,
                instance_id=self._lifecycle.instance_id,
                status="completed",
                reference_status=ref_resp.status,
                duration_ms=duration_ms,
            )
        finally:
            self._semaphore.release()
            self._lifecycle.release_task(succeeded=succeeded)
