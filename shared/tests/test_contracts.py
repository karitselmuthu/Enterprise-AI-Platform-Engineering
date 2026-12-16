"""Unit tests for shared platform contracts."""

import pytest
from pydantic import ValidationError

from platform_shared.contracts import ErrorEnvelope, PhaseHealth, ServiceRequest, ServiceResponse


@pytest.mark.unit
def test_service_request_defaults_and_validation() -> None:
    req = ServiceRequest(
        tenant_id="acme-corp",
        actor_id="user-01",
        category="access-request",
        payload={"resource": "sandbox-s3"},
    )
    assert req.request_id
    assert req.tenant_id == "acme-corp"

    with pytest.raises(ValidationError):
        ServiceRequest(tenant_id="", actor_id="user-01", category="access-request")


@pytest.mark.unit
def test_service_response_and_error_envelope() -> None:
    resp = ServiceResponse(
        request_id="req-123",
        status="accepted",
        layer="01-api-gateway-ingress",
        data={"queued": True},
    )
    err = ErrorEnvelope(
        request_id="req-123",
        error_code="UPSTREAM_TIMEOUT",
        message="Downstream compute timed out",
        retryable=True,
        layer="01-api-gateway-ingress",
    )
    health = PhaseHealth(phase="01-api-gateway-ingress", healthy=True, dependencies={"gw": "ok"})

    assert resp.status == "accepted"
    assert err.retryable is True
    assert health.healthy is True
