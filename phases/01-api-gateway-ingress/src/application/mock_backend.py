"""Simulated downstream service backend with fault, timeout, and failover hooks."""

import time
from dataclasses import dataclass, field
from typing import Any

from handlers.error_handler import BackendTimeoutError, BackendUnavailableError
from platform_shared import ServiceRequest
from reference_app import handle_service_request

from application.models import GatewayRequest


@dataclass
class MockBackend:
    """Controllable downstream mock backend isolating Phase 01 from Phase 02+."""

    name: str = "primary-backend"
    available: bool = True
    artificial_delay_seconds: float = 0.0
    calls: int = 0
    processed_ids: list[str] = field(default_factory=list)

    def process(self, request: GatewayRequest, timeout_seconds: float) -> dict[str, Any]:
        """Simulate executing the request with availability and timeout checks."""
        if not self.available:
            raise BackendUnavailableError(f"Downstream '{self.name}' is unavailable")

        if self.artificial_delay_seconds > timeout_seconds:
            if timeout_seconds > 0:
                time.sleep(min(timeout_seconds, 0.05))
            raise BackendTimeoutError(
                f"Downstream '{self.name}' exceeded timeout ({timeout_seconds}s)"
            )

        if self.artificial_delay_seconds > 0:
            time.sleep(self.artificial_delay_seconds)

        self.calls += 1
        self.processed_ids.append(request.request_id)

        shared_req = ServiceRequest(
            request_id=request.request_id,
            tenant_id=request.tenant_id,
            actor_id=request.actor_id,
            category=request.category,
            payload=request.payload,
        )
        ref_resp = handle_service_request(shared_req)
        return {
            "backend": self.name,
            "reference_status": ref_resp.status,
            "tenant_id": request.tenant_id,
            "category": request.category,
            "payload_keys": sorted(request.payload.keys()),
        }


class BackendRouter:
    """Route requests to primary backend with optional failover to an alternate backend."""

    def __init__(
        self,
        primary: MockBackend,
        alternate: MockBackend | None = None,
        failover_enabled: bool = True,
    ) -> None:
        self.primary = primary
        self.alternate = alternate
        self.failover_enabled = failover_enabled

    def dispatch(self, request: GatewayRequest, timeout_seconds: float) -> dict[str, Any]:
        """Invoke primary backend, failing over to alternate when configured."""
        try:
            result = self.primary.process(request, timeout_seconds=timeout_seconds)
            result["failover_used"] = False
            return result
        except BackendUnavailableError:
            if (
                self.failover_enabled
                and self.alternate is not None
                and self.alternate.available
            ):
                result = self.alternate.process(request, timeout_seconds=timeout_seconds)
                result["failover_used"] = True
                return result
            raise

    def is_ready(self) -> bool:
        """Return True if primary or failover-enabled alternate backend is healthy."""
        if self.primary.available:
            return True
        return bool(
            self.failover_enabled and self.alternate is not None and self.alternate.available
        )
