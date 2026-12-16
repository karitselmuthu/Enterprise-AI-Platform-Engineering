"""Unit tests for the reference enterprise service request application."""

import pytest

from platform_shared import ServiceRequest
from reference_app import handle_service_request


@pytest.mark.unit
def test_supported_service_request_is_accepted() -> None:
    req = ServiceRequest(
        tenant_id="tenant-a",
        actor_id="alice",
        category="knowledge-query",
        payload={"question": "What is the SLA for Phase 01?"},
    )
    resp = handle_service_request(req)
    assert resp.status == "accepted"
    assert resp.request_id == req.request_id
    assert resp.data["category"] == "knowledge-query"


@pytest.mark.negative
def test_unsupported_category_is_rejected() -> None:
    req = ServiceRequest(
        tenant_id="tenant-a",
        actor_id="alice",
        category="unknown-action",
        payload={},
    )
    resp = handle_service_request(req)
    assert resp.status == "rejected"
    assert "Unsupported category" in resp.data["reason"]
