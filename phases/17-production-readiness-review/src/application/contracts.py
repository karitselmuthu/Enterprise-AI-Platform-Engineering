"""Contracts for Phase 17 Enterprise Architecture and Production-Readiness Review."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["APPROVED", "CONDITIONAL_APPROVAL", "BLOCKED"]
RiskSeverity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
RiskStatus = Literal["OPEN", "MITIGATED", "DEFERRED", "WAIVED"]
TargetEnv = Literal["sandbox", "staging", "production"]


class RiskItem(BaseModel):
    """Tracked architectural, quota, FinOps, or resilience risk in the PRR register."""

    risk_id: str = Field(..., min_length=3, max_length=32)
    title: str = Field(..., min_length=3, max_length=160)
    severity: RiskSeverity
    status: RiskStatus
    category: Literal["reliability_dr", "quota", "finops", "security", "integration"]
    owner: str = Field(..., min_length=2, max_length=64)
    mitigation: str = Field(..., min_length=5, max_length=400)
    blocks_production: bool = False
    waived_by: str | None = None
    waiver_reason: str | None = None


class PillarCheck(BaseModel):
    """Evaluation outcome for a single Enterprise PRR review pillar."""

    pillar: str
    passed: bool
    score: float = Field(..., ge=0.0, le=100.0)
    evidence: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class PRREvaluateRequest(BaseModel):
    """Input criteria for evaluating platform-wide production readiness."""

    release_tag: str = Field(default="v0.17.0-phase-17", min_length=3, max_length=64)
    target_environment: TargetEnv = Field(default="sandbox")
    include_live_inventory: bool = Field(default=True)
    confirm_sandbox_cleanup: bool = Field(default=True)
    require_multi_region_dr: bool = Field(default=False)
    devsecops_critical_high: int = Field(default=0, ge=0, le=1000)
    monthly_budget_usd: float = Field(default=15.0, gt=0.0, le=10000.0)
    correlation_id: str | None = Field(default=None, max_length=128)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "release_tag": "v0.17.0-phase-17",
                "target_environment": "sandbox",
                "include_live_inventory": True,
                "confirm_sandbox_cleanup": True,
                "require_multi_region_dr": False,
                "devsecops_critical_high": 0,
                "monthly_budget_usd": 15.0,
                "correlation_id": "corr-p17-demo-001",
            }
        }
    )


class ProductionReadinessReport(BaseModel):
    """Consolidated PRR assessment across Architecture, Security, Reliability, FinOps & Ops."""

    review_id: str
    correlation_id: str
    release_tag: str
    target_environment: TargetEnv
    verdict: Verdict
    overall_score: float
    phases_inventoried: int
    pillars: list[PillarCheck]
    open_risks: list[RiskItem]
    blocking_reasons: list[str]
    cleanup_verified: bool
    audit_log_group: str
    signed_off: bool = False
    signed_off_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PRRSignoffRequest(BaseModel):
    """Explicit operational release sign-off linked to a evaluated PRR report."""

    review_id: str = Field(..., min_length=4, max_length=64)
    approver: str = Field(default="platform-lead-01", min_length=2, max_length=64)
    caller_role: str = Field(default="prr-approver", min_length=2, max_length=64)
    notes: str = Field(
        default="Sandbox sign-off after Phase 01-16 checks & cleanup", min_length=3, max_length=300
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "review_id": "prr-12345678",
                "approver": "platform-lead-01",
                "caller_role": "prr-approver",
                "notes": "Approve sandbox baseline with deferred prod DR items tracked",
            }
        }
    )


class RiskWaiverRequest(BaseModel):
    """Controlled risk exception record with explicit owner and reason."""

    approver: str = Field(..., min_length=2, max_length=64)
    reason: str = Field(..., min_length=5, max_length=300)
    allow_critical_override: bool = Field(default=False)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "approver": "security-lead-01",
                "reason": "Tracked quota increase ticket pending for sandbox Lambda limit",
                "allow_critical_override": False,
            }
        }
    )


class PRRFaultToggleRequest(BaseModel):
    """Test-only fault injection toggle for validating PRR fail-closed behavior."""

    target: Literal["cloudwatch", "iam_denied", "budgets", "unclean_sandbox"]
    fault_active: bool
    source: Literal["test-config", "synthetic-fixture"] = Field(default="test-config")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "target": "cloudwatch",
                "fault_active": False,
                "source": "test-config",
            }
        }
    )


class PlatformInventorySummary(BaseModel):
    """Read-only summary of built monorepo phases collected from disk."""

    phases_checked: int
    complete_assessments: int
    local_testing_guides: int
    dockerfiles_present: int
    runbooks_present: int
    phase_details: list[dict[str, Any]]
