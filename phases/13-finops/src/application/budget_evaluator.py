"""Per-tenant budget evaluation, threshold alerts, and optimization recommendations."""

from config.settings import FinOpsSettings

from application.cost_service import CostService
from application.models import BudgetStatusResponse


class BudgetEvaluator:
    """Evaluates tenant spend against USD thresholds and emits optimization advice."""

    def __init__(self, settings: FinOpsSettings, cost_service: CostService) -> None:
        self.settings = settings
        self.cost_service = cost_service
        self._budgets_usd: dict[str, float] = {}

    def set_budget(self, tenant_id: str, monthly_budget_usd: float) -> None:
        """Set explicit budget limit for a tenant."""
        self._budgets_usd[tenant_id] = monthly_budget_usd

    def evaluate(self, tenant_id: str) -> BudgetStatusResponse:
        """Compute budget utilization % and return OK / WARNING / EXCEEDED status."""
        budget = self._budgets_usd.get(tenant_id, self.settings.default_tenant_budget_usd)
        spend = self.cost_service.get_tenant_spend(tenant_id)
        util_pct = round((spend / budget) * 100.0, 2) if budget > 0 else 100.0

        if spend > budget:
            status = "EXCEEDED"
            hint = "Throttle or downgrade reasoning-pro requests to fast-lite immediately."
        elif util_pct >= self.settings.alert_threshold_pct:
            status = "WARNING"
            hint = "Route routine classification and QA tasks from reasoning-pro to balanced-std."
        else:
            status = "OK"
            hint = "Within budget target; continue monitoring per-tenant unit cost."

        return BudgetStatusResponse(
            tenant_id=tenant_id,
            total_spend_usd=spend,
            monthly_budget_usd=budget,
            utilization_pct=util_pct,
            status=status,
            optimization_hint=hint,
        )
