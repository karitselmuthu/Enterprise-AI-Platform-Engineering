"""FastAPI routes for Phase 17 Enterprise Architecture & Production-Readiness Review."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from handlers.aws_governance_adapter import (
    BudgetUnavailableError,
    GovernanceAccessDeniedError,
    TelemetryUnavailableError,
)

from application.contracts import (
    PlatformInventorySummary,
    ProductionReadinessReport,
    PRREvaluateRequest,
    PRRFaultToggleRequest,
    PRRSignoffRequest,
    RiskItem,
    RiskWaiverRequest,
)
from application.prr_engine import (
    FaultInjectionDisabledError,
    ReviewNotFoundError,
    RiskWaiverBlockedError,
    SignoffBlockedError,
)


def build_prr_router() -> APIRouter:
    """Create the Phase 17 Production-Readiness Review router."""
    router = APIRouter(prefix="/prr", tags=["phase-17-prr"])

    @router.get(
        "/inventory",
        response_model=PlatformInventorySummary,
        summary="Inspect Phase 01-16 artifact inventory (read-only)",
        description="Scans assessments, runbooks, Dockerfiles, and LOCAL_TESTING guides read-only.",
    )
    async def get_inventory(request: Request) -> PlatformInventorySummary:
        return request.app.state.container.engine.inventory()

    @router.post(
        "/evaluate",
        response_model=ProductionReadinessReport,
        summary="Evaluate enterprise production readiness across pillars (side-effecting audit)",
        description=(
            "Evaluates Architecture, Security/DevSecOps, Reliability/DR, FinOps/Quotas, and "
            "Observability, emitting sanitized CloudWatch Logs & metric summaries. Fails closed "
            "(503/403) if telemetry or IAM access is denied."
        ),
    )
    async def evaluate_prr(
        body: PRREvaluateRequest, request: Request, response: Response
    ) -> ProductionReadinessReport:
        container = request.app.state.container
        try:
            report = container.engine.evaluate(body)
        except GovernanceAccessDeniedError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "IAM_ACCESS_DENIED", "message": str(exc)},
            ) from exc
        except (TelemetryUnavailableError, BudgetUnavailableError) as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "GOVERNANCE_DEPENDENCY_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-ID"] = report.correlation_id
        return report

    @router.post(
        "/signoff",
        response_model=ProductionReadinessReport,
        summary="Record release sign-off for a passing/conditional review (STATE-MUTATING)",
        description=(
            "STATE-MUTATING: Requires caller_role='prr-approver' and non-BLOCKED verdict. "
            "Rejects BLOCKED reviews with 409 SIGNOFF_BLOCKED."
        ),
    )
    async def signoff_prr(body: PRRSignoffRequest, request: Request) -> ProductionReadinessReport:
        container = request.app.state.container
        try:
            return container.engine.signoff(body)
        except ReviewNotFoundError as exc:
            raise HTTPException(
                status_code=404, detail={"error_code": "REVIEW_NOT_FOUND", "message": str(exc)}
            ) from exc
        except SignoffBlockedError as exc:
            status = 403 if "SIGN_OFF_DENIED" in str(exc) else 409
            code = "SIGN_OFF_DENIED" if status == 403 else "SIGNOFF_BLOCKED"
            raise HTTPException(
                status_code=status, detail={"error_code": code, "message": str(exc)}
            ) from exc

    @router.get(
        "/risks",
        response_model=list[RiskItem],
        summary="List tracked platform risks and deferrals (read-only)",
        description="Returns PRR-01..03 and any registered open/deferred/waived risks.",
    )
    async def list_risks(request: Request) -> list[RiskItem]:
        return request.app.state.container.engine.list_risks()

    @router.post(
        "/risks/{risk_id}/waive",
        response_model=RiskItem,
        summary="Record explicit risk waiver/exception (STATE-MUTATING)",
        description="STATE-MUTATING: Waives non-blocking risk or requires allow_critical_override.",
    )
    async def waive_risk(
        risk_id: str, body: RiskWaiverRequest, request: Request
    ) -> RiskItem:
        container = request.app.state.container
        try:
            return container.engine.waive_risk(risk_id, body)
        except ReviewNotFoundError as exc:
            raise HTTPException(
                status_code=404, detail={"error_code": "RISK_NOT_FOUND", "message": str(exc)}
            ) from exc
        except RiskWaiverBlockedError as exc:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "RISK_WAIVER_BLOCKED", "message": str(exc)},
            ) from exc

    @router.post(
        "/faults/toggle",
        summary="Toggle test-only governance faults (STATE-MUTATING, TEST CONFIG ONLY)",
        description=(
            "STATE-MUTATING FAULT INJECTION: Simulates CloudWatch, IAM denial, Budget outage, "
            "or uncleaned sandbox detection. Requires ALLOW_FAULT_INJECTION=true outside prod."
        ),
    )
    async def toggle_fault(body: PRRFaultToggleRequest, request: Request) -> dict[str, Any]:
        container = request.app.state.container
        try:
            container.engine.assert_fault_toggle_allowed(body.source, body.fault_active)
        except FaultInjectionDisabledError as exc:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "FAULT_INJECTION_DISABLED", "message": str(exc)},
            ) from exc
        adapter = container.adapter
        if body.target == "cloudwatch":
            adapter.fault_cloudwatch_down = body.fault_active
        elif body.target == "iam_denied":
            adapter.fault_iam_denied = body.fault_active
        elif body.target == "budgets":
            adapter.fault_budget_unavailable = body.fault_active
        elif body.target == "unclean_sandbox":
            adapter.fault_unclean_sandbox = body.fault_active
        return {"target": body.target, "fault_active": body.fault_active}

    @router.get(
        "/audit/logs",
        summary="Inspect sanitized PRR CloudWatch audit logs & metrics (read-only)",
        description="Returns buffered structured audit logs and CloudWatch metrics.",
    )
    async def audit_logs(request: Request) -> dict[str, Any]:
        adapter = request.app.state.container.adapter
        return {
            "log_count": len(adapter.audit_logs),
            "metric_count": len(adapter.metrics_emitted),
            "logs": adapter.audit_logs[-25:],
            "metrics": adapter.metrics_emitted[-25:],
        }

    return router
