"""FastAPI routes for Phase 10 Security, Governance & Runtime Guardrails."""

from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request, Response
from handlers.secrets_adapter import SecretBackendUnavailableError, SecretNotFoundError

from application.models import (
    GuardrailCheckResponse,
    InputGuardrailRequest,
    OutputGuardrailRequest,
    PolicyDecision,
    PolicyEvaluateRequest,
    SecretAccessRequest,
    SecretAccessResponse,
    ToggleOutageRequest,
)
from application.policy_service import PolicyEngineUnavailableError


def build_security_router() -> APIRouter:
    """Create API router for security policy, guardrails, secrets, and audit endpoints."""
    router = APIRouter()

    @router.post(
        "/policies/evaluate",
        response_model=PolicyDecision,
        summary="Evaluate RBAC policy and optional prompt safety",
        description=(
            "Evaluates tenant/actor identity, role allowlists for tools and classifications, "
            "secret prefix permissions, and optional prompt injection safety. Fails closed with "
            "HTTP 503 if the policy engine is in outage mode."
        ),
    )
    async def evaluate_policy(
        payload: PolicyEvaluateRequest,
        request: Request,
        response: Response,
        x_correlation_id: str = Header(default=""),
    ) -> PolicyDecision:
        container = request.app.state.container
        try:
            decision = container.policy_service.evaluate_policy(
                payload,
                header_correlation_id=x_correlation_id,
            )
        except PolicyEngineUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "POLICY_ENGINE_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = decision.correlation_id
        return decision

    @router.post(
        "/guardrails/input",
        response_model=GuardrailCheckResponse,
        summary="Screen input prompt against size and injection rules",
        description=(
            "Checks prompt character cap and prompt-injection signatures. Returns safe=false "
            "with reason_code on violations, or HTTP 503 when fail-closed outage is active."
        ),
    )
    async def guardrails_input(
        payload: InputGuardrailRequest,
        request: Request,
        response: Response,
        x_correlation_id: str = Header(default=""),
    ) -> GuardrailCheckResponse:
        container = request.app.state.container
        try:
            result = container.policy_service.check_input_guardrail(
                payload,
                header_correlation_id=x_correlation_id,
            )
        except PolicyEngineUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "POLICY_ENGINE_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = result.correlation_id
        return result

    @router.post(
        "/guardrails/output",
        response_model=GuardrailCheckResponse,
        summary="Redact PII and synthetic credentials from output text",
        description=(
            "Scans downstream model or tool text for emails, phone numbers, SSNs, and API token "
            "patterns, returning redacted output without logging raw secrets."
        ),
    )
    async def guardrails_output(
        payload: OutputGuardrailRequest,
        request: Request,
        response: Response,
        x_correlation_id: str = Header(default=""),
    ) -> GuardrailCheckResponse:
        container = request.app.state.container
        try:
            result = container.policy_service.check_output_guardrail(
                payload,
                header_correlation_id=x_correlation_id,
            )
        except PolicyEngineUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "POLICY_ENGINE_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = result.correlation_id
        return result

    @router.post(
        "/secrets/read",
        response_model=SecretAccessResponse,
        summary="Retrieve KMS-protected secret metadata under RBAC control",
        description=(
            "Verifies caller can_read_secrets permission and /eaipe/phase10 secret prefix before "
            "reading from memory or LocalStack Secrets Manager + KMS. Returns 403 on policy denial "
            "and 503 if secrets/KMS backend is unavailable."
        ),
    )
    async def read_secret(
        payload: SecretAccessRequest,
        request: Request,
        response: Response,
        x_correlation_id: str = Header(default=""),
    ) -> SecretAccessResponse:
        container = request.app.state.container
        try:
            result = container.policy_service.read_secret(
                payload,
                header_correlation_id=x_correlation_id,
            )
        except PermissionError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": str(exc), "message": "Role not permitted to read secret"},
            ) from exc
        except SecretNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail={"error_code": "SECRET_NOT_FOUND", "message": str(exc)},
            ) from exc
        except (PolicyEngineUnavailableError, SecretBackendUnavailableError) as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "SECRETS_BACKEND_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = result.correlation_id
        return result

    @router.get(
        "/audit/logs",
        summary="Inspect sanitized security decision audit trail",
        description=(
            "Returns recent security and guardrail audit events with zero secret plaintext."
        ),
    )
    async def get_audit_logs(request: Request) -> dict[str, Any]:
        logs = request.app.state.container.policy_service.get_audit_logs()
        return {"count": len(logs), "events": logs}

    @router.post(
        "/admin/toggle-outage",
        summary="Simulate or recover policy/secrets backend outages",
        description=(
            "STATE-MUTATING FAULT INJECTION ENDPOINT: toggles policy_outage or secrets_outage to "
            "exercise fail-closed HTTP 503 behavior and subsequent recovery."
        ),
    )
    async def toggle_outage(payload: ToggleOutageRequest, request: Request) -> dict[str, bool]:
        container = request.app.state.container
        if payload.policy_outage is not None:
            container.policy_service.policy_outage = payload.policy_outage
        if payload.secrets_outage is not None:
            container.secrets_adapter.outage = payload.secrets_outage
        return {
            "policy_outage": container.policy_service.policy_outage,
            "secrets_outage": container.secrets_adapter.outage,
        }

    return router
