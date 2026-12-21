"""Pydantic schemas with Swagger examples for Phase 13 FinOps & Cost Optimization."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CostRecordRequest(BaseModel):
    """Usage record submitted for tag validation and USD cost attribution."""

    correlation_id: str = Field(..., min_length=1, max_length=128)
    tenant_id: str = Field(..., max_length=64)
    workload: str = Field(..., max_length=64)
    environment: str = Field(..., max_length=32)
    model_id: str = Field(..., min_length=1, max_length=64)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    compute_seconds: float = Field(default=0.0, ge=0.0)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "correlation_id": "corr-finops-demo-01",
                "tenant_id": "acme-fin",
                "workload": "sla-agent",
                "environment": "local",
                "model_id": "balanced-std",
                "input_tokens": 1200,
                "output_tokens": 350,
                "compute_seconds": 0.4,
            }
        }
    )


class CostAttributionRecord(BaseModel):
    """Calculated cost record attributed to tenant, workload, environment, and model."""

    record_id: str
    correlation_id: str
    tenant_id: str
    workload: str
    environment: str
    model_id: str
    input_tokens: int
    output_tokens: int
    compute_seconds: float
    token_cost_usd: float
    compute_cost_usd: float
    total_cost_usd: float


class BudgetConfigRequest(BaseModel):
    """Configure per-tenant monthly USD spending limit."""

    tenant_id: str = Field(..., min_length=1, max_length=64)
    monthly_budget_usd: float = Field(..., gt=0.0)

    model_config = ConfigDict(
        json_schema_extra={"example": {"tenant_id": "acme-fin", "monthly_budget_usd": 5.0}}
    )


class BudgetStatusResponse(BaseModel):
    """Current spend vs budget evaluation and model optimization guidance."""

    tenant_id: str
    total_spend_usd: float
    monthly_budget_usd: float
    utilization_pct: float
    status: Literal["OK", "WARNING", "EXCEEDED"]
    optimization_hint: str


class BillingOutageToggleRequest(BaseModel):
    """STATE-MUTATING FAULT INJECTION: toggle cost collector unavailability."""

    outage: bool

    model_config = ConfigDict(json_schema_extra={"example": {"outage": False}})
