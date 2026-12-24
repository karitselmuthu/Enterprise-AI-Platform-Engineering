"""Simulated workflow step handlers and fault/failover behavior for Phase 03."""

import re
import time
from collections.abc import Callable
from typing import Any

from platform_shared.pii import redact_personal_ids

from handlers.state_store import StoredExecution

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


class TransientTaskError(RuntimeError):
    """Retryable transient step error (e.g., temporary downstream timeout)."""


class PermanentTaskError(ValueError):
    """Non-retryable business or validation failure."""


class MalformedOutputError(ValueError):
    """Non-retryable step contract violation triggered by malformed step output."""


class StepTimeoutError(TimeoutError):
    """Raised when a step exceeds the configured timeout budget."""


def redact_sensitive_fields(data: Any, redact_keys: tuple[str, ...]) -> Any:
    """Recursively mask sensitive keys before logging or tracing."""
    if isinstance(data, dict):
        return {
            key: (
                "[REDACTED]"
                if str(key).lower() in redact_keys
                else redact_sensitive_fields(val, redact_keys)
            )
            for key, val in data.items()
        }
    if isinstance(data, list):
        return [redact_sensitive_fields(item, redact_keys) for item in data]
    if isinstance(data, str):
        masked, _ = redact_personal_ids(data)
        return _EMAIL_RE.sub("[REDACTED_EMAIL]", masked)
    return data


class TaskHandlerRegistry:
    """Executes each step of receive -> validate -> process -> verify -> complete."""

    def __init__(
        self,
        failover_enabled: bool = True,
        process_executor: Callable[[StoredExecution, float], dict[str, Any]] | None = None,
    ) -> None:
        self._failover_enabled = failover_enabled
        self._process_executor = process_executor
        self._primary_healthy = True
        self._standby_healthy = True

    def set_primary_healthy(self, healthy: bool) -> None:
        self._primary_healthy = healthy

    def set_standby_healthy(self, healthy: bool) -> None:
        self._standby_healthy = healthy

    def is_processor_ready(self) -> bool:
        if self._primary_healthy:
            return True
        return self._failover_enabled and self._standby_healthy

    def execute_step(
        self,
        step: str,
        stored: StoredExecution,
        *,
        step_timeout_seconds: float,
    ) -> dict[str, Any]:
        """Run a single named workflow step with fault and timeout simulation."""
        req = stored.request

        if step == "receive":
            return {
                "accepted": True,
                "tenant_id": req.tenant_id,
                "category": req.category,
                "payload_keys": sorted(req.payload.keys()),
            }

        if step == "validate":
            if not req.payload:
                raise PermanentTaskError("Payload cannot be empty during ValidateRequest")
            return {"valid": True, "category": req.category}

        if step == "process":
            if self._process_executor is not None:
                return self._process_executor(stored, step_timeout_seconds)

            if stored.step_delay_seconds > 0:
                if stored.step_delay_seconds > step_timeout_seconds:
                    time.sleep(min(step_timeout_seconds, 0.05))
                    raise StepTimeoutError(
                        f"ProcessTask exceeded {step_timeout_seconds}s timeout "
                        f"(requested {stored.step_delay_seconds}s)"
                    )
                time.sleep(stored.step_delay_seconds)

            if stored.permanent_error:
                raise PermanentTaskError("Simulated non-retryable downstream rejection")

            if stored.remaining_transient_failures > 0:
                stored.remaining_transient_failures -= 1
                raise TransientTaskError("Simulated transient downstream failure")

            if stored.malformed_output:
                raw_output: dict[str, Any] = {"unexpected": "missing_summary_field"}
            else:
                processor = "primary-worker"
                failover_used = False
                if stored.primary_unavailable or not self._primary_healthy:
                    if self._failover_enabled and self._standby_healthy:
                        processor = "standby-worker"
                        failover_used = True
                    else:
                        raise TransientTaskError("Primary task worker unavailable and no standby")
                raw_output = {
                    "processed": True,
                    "processor": processor,
                    "failover_used": failover_used,
                    "summary": f"Processed {req.category} for {req.tenant_id}",
                }

            if "summary" not in raw_output or not raw_output.get("processed"):
                raise MalformedOutputError("ProcessTask produced malformed output without summary")
            return raw_output

        if step == "verify":
            proc_out = stored.detail.step_outputs.get("process", {})
            if not proc_out.get("processed"):
                raise MalformedOutputError("Missing checkpoint output from ProcessTask")
            return {"verified": True, "processor": proc_out.get("processor", "primary-worker")}

        if step == "complete":
            return {
                "completed": True,
                "steps_finished": 5,
                "tenant_id": req.tenant_id,
            }

        raise PermanentTaskError(f"Unknown workflow step: {step}")
