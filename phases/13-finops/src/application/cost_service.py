"""Usage attribution, rate pricing, and tenant/model spend rollup service."""

import uuid
from collections import deque
from typing import Any

from config.settings import FinOpsSettings

from application.models import CostAttributionRecord, CostRecordRequest


class MissingCostTagsError(ValueError):
    """Raised when mandatory allocation tags are blank or missing."""


class UnknownModelRateError(KeyError):
    """Raised when usage references a model without configured FinOps pricing."""


class CostBackendUnavailableError(RuntimeError):
    """Raised when cost collector backend is unavailable."""


class CostService:
    """Calculates USD unit costs and maintains attributed usage ledgers."""

    def __init__(self, settings: FinOpsSettings) -> None:
        self.settings = settings
        self.outage = False
        self._records: deque[CostAttributionRecord] = deque(maxlen=5000)
        self._tenant_spend: dict[str, float] = {}
        self._model_spend: dict[str, float] = {}

    def record_usage(self, req: CostRecordRequest) -> CostAttributionRecord:
        """Validate tags and compute deterministic token + compute USD cost."""
        if self.outage:
            raise CostBackendUnavailableError("FinOps cost collector temporarily unavailable")

        tag_values = {
            "tenant_id": req.tenant_id.strip(),
            "workload": req.workload.strip(),
            "environment": req.environment.strip(),
        }
        missing = [t for t in self.settings.required_tags if not tag_values.get(t)]
        if missing:
            raise MissingCostTagsError(f"Missing mandatory FinOps tags: {', '.join(missing)}")

        rates = self.settings.model_rates or {}
        if req.model_id not in rates:
            raise UnknownModelRateError(f"No rate configured for model_id: {req.model_id}")

        rate = rates[req.model_id]
        token_cost = (req.input_tokens / 1000.0) * rate.per_1k_input_tokens + (
            req.output_tokens / 1000.0
        ) * rate.per_1k_output_tokens
        compute_cost = req.compute_seconds * self.settings.compute_per_second
        total_cost = round(token_cost + compute_cost, 6)

        rec = CostAttributionRecord(
            record_id=f"cost-{uuid.uuid4().hex[:10]}",
            correlation_id=req.correlation_id,
            tenant_id=tag_values["tenant_id"],
            workload=tag_values["workload"],
            environment=tag_values["environment"],
            model_id=req.model_id,
            input_tokens=req.input_tokens,
            output_tokens=req.output_tokens,
            compute_seconds=req.compute_seconds,
            token_cost_usd=round(token_cost, 6),
            compute_cost_usd=round(compute_cost, 6),
            total_cost_usd=total_cost,
        )
        self._records.append(rec)
        self._tenant_spend[rec.tenant_id] = round(
            self._tenant_spend.get(rec.tenant_id, 0.0) + total_cost, 6
        )
        self._model_spend[rec.model_id] = round(
            self._model_spend.get(rec.model_id, 0.0) + total_cost, 6
        )
        return rec

    def get_tenant_spend(self, tenant_id: str) -> float:
        """Return cumulative spend for a tenant."""
        return round(self._tenant_spend.get(tenant_id, 0.0), 6)

    def get_records(self, *, correlation_id: str | None = None) -> list[dict[str, Any]]:
        """Query attributed cost records, optionally filtered by correlation_id."""
        items = list(self._records)
        if correlation_id:
            items = [item for item in items if item.correlation_id == correlation_id]
        return [item.model_dump() for item in items]

    def summary(self) -> dict[str, Any]:
        """Return consolidated spend by tenant and model."""
        return {
            "record_count": len(self._records),
            "total_platform_spend_usd": round(sum(self._tenant_spend.values()), 6),
            "tenant_spend_usd": dict(self._tenant_spend),
            "model_spend_usd": dict(self._model_spend),
        }
