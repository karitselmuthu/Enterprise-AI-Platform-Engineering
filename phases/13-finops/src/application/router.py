"""FastAPI routes for Phase 13 FinOps & Cost Optimization."""

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, Response

from application.cost_service import (
    CostBackendUnavailableError,
    MissingCostTagsError,
    UnknownModelRateError,
)
from application.models import (
    BillingOutageToggleRequest,
    BudgetConfigRequest,
    BudgetStatusResponse,
    CostAttributionRecord,
    CostRecordRequest,
)


def build_finops_router() -> APIRouter:
    """Create FastAPI router exposing usage attribution, budgets, summary, and outage toggles."""
    router = APIRouter()

    @router.post(
        "/finops/usage",
        response_model=CostAttributionRecord,
        summary="Record tagged token and compute usage for cost attribution",
        description=(
            "Validates mandatory tenant/workload/environment tags and calculates deterministic "
            "USD token + compute cost. Returns 422 on missing tags, 400 on unknown model rates, "
            "and 503 during collector outages."
        ),
    )
    async def record_usage(
        payload: CostRecordRequest,
        request: Request,
        response: Response,
    ) -> CostAttributionRecord:
        cs = request.app.state.container.cost_service
        try:
            rec = cs.record_usage(payload)
        except MissingCostTagsError as exc:
            raise HTTPException(
                status_code=422,
                detail={"error_code": "MISSING_COST_TAGS", "message": str(exc)},
            ) from exc
        except UnknownModelRateError as exc:
            raise HTTPException(
                status_code=400,
                detail={"error_code": "UNKNOWN_MODEL_RATE", "message": str(exc)},
            ) from exc
        except CostBackendUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail={"error_code": "FINOPS_BACKEND_UNAVAILABLE", "message": str(exc)},
            ) from exc
        response.headers["X-Correlation-Id"] = rec.correlation_id
        return rec

    @router.get(
        "/finops/records",
        summary="Query attributed usage records",
        description="Returns cost records optionally filtered by correlation_id.",
    )
    async def list_records(
        request: Request,
        correlation_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        items = request.app.state.container.cost_service.get_records(correlation_id=correlation_id)
        return {"count": len(items), "records": items}

    @router.post(
        "/finops/budgets",
        response_model=BudgetStatusResponse,
        summary="Set monthly USD budget cap for a tenant",
        description="Configures monthly budget threshold and returns updated utilization.",
    )
    async def set_budget(
        payload: BudgetConfigRequest,
        request: Request,
    ) -> BudgetStatusResponse:
        be = request.app.state.container.budget_evaluator
        be.set_budget(payload.tenant_id, payload.monthly_budget_usd)
        return be.evaluate(payload.tenant_id)

    @router.get(
        "/finops/budgets/{tenant_id}",
        response_model=BudgetStatusResponse,
        summary="Evaluate tenant budget utilization and optimization advice",
        description="Returns OK, WARNING (>= 80%), or EXCEEDED (> 100%) status plus hints.",
    )
    async def check_budget(tenant_id: str, request: Request) -> BudgetStatusResponse:
        return request.app.state.container.budget_evaluator.evaluate(tenant_id)

    @router.get(
        "/finops/summary",
        summary="Inspect consolidated platform spend by tenant and model",
        description="Returns total spend and per-tenant / per-model attribution breakdown.",
    )
    async def summary(request: Request) -> dict[str, Any]:
        return request.app.state.container.cost_service.summary()

    @router.post(
        "/finops/admin/toggle-outage",
        summary="Simulate cost collector outage and recovery",
        description="STATE-MUTATING FAULT INJECTION ENDPOINT: toggles billing collector outage.",
    )
    async def toggle_outage(
        payload: BillingOutageToggleRequest,
        request: Request,
    ) -> dict[str, bool]:
        cs = request.app.state.container.cost_service
        cs.outage = payload.outage
        return {"outage": cs.outage}

    return router
