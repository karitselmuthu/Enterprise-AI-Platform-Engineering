"""Minimal service request handler exercising shared contracts."""

from platform_shared import ServiceRequest, ServiceResponse, get_logger

logger = get_logger(__name__)

SUPPORTED_CATEGORIES = frozenset(
    {
        "access-request",
        "knowledge-query",
        "incident-triage",
        "deployment-approval",
    }
)


def handle_service_request(request: ServiceRequest) -> ServiceResponse:
    """Process an enterprise service request and return a canonical response."""
    if request.category not in SUPPORTED_CATEGORIES:
        logger.warning("Rejected unsupported category %s", request.category)
        return ServiceResponse(
            request_id=request.request_id,
            status="rejected",
            layer="reference-app",
            data={"reason": f"Unsupported category: {request.category}"},
        )

    logger.info("Accepted request %s for tenant %s", request.request_id, request.tenant_id)
    return ServiceResponse(
        request_id=request.request_id,
        status="accepted",
        layer="reference-app",
        data={
            "tenant_id": request.tenant_id,
            "category": request.category,
            "payload_keys": sorted(request.payload.keys()),
        },
    )
