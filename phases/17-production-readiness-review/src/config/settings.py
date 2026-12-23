"""Configuration settings for 17-production-readiness-review."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for Phase 17 Production-Readiness Review."""

    phase_name: str = "17-production-readiness-review"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
    use_localstack: bool = os.getenv("USE_LOCALSTACK", "false").lower() == "true"
    use_aws: bool = os.getenv("USE_AWS", "false").lower() == "true"
    allow_fault_injection: bool = os.getenv("ALLOW_FAULT_INJECTION", "false").lower() == "true"
    min_readiness_score: float = float(os.getenv("PRR_MIN_SCORE", "85.0"))
    monthly_budget_limit_usd: float = float(os.getenv("PRR_BUDGET_LIMIT_USD", "15.0"))
    log_group_name: str = os.getenv("PRR_LOG_GROUP", "/aws/eaipe/eaipe-phase17-prr")
    dashboard_name: str = os.getenv("PRR_DASHBOARD_NAME", "eaipe-phase17-prr-dashboard")
    alarm_name: str = os.getenv("PRR_ALARM_NAME", "eaipe-phase17-prr-blocked-alarm")


def load_prr_settings() -> PhaseSettings:
    """Load current environment variables into an immutable PhaseSettings snapshot."""
    return PhaseSettings(
        environment=os.getenv("PLATFORM_ENV", "local"),
        aws_region=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        use_localstack=os.getenv("USE_LOCALSTACK", "false").lower() == "true",
        use_aws=os.getenv("USE_AWS", "false").lower() == "true",
        allow_fault_injection=os.getenv("ALLOW_FAULT_INJECTION", "false").lower() == "true",
        min_readiness_score=float(os.getenv("PRR_MIN_SCORE", "85.0")),
        monthly_budget_limit_usd=float(os.getenv("PRR_BUDGET_LIMIT_USD", "15.0")),
        log_group_name=os.getenv("PRR_LOG_GROUP", "/aws/eaipe/eaipe-phase17-prr"),
        dashboard_name=os.getenv("PRR_DASHBOARD_NAME", "eaipe-phase17-prr-dashboard"),
        alarm_name=os.getenv("PRR_ALARM_NAME", "eaipe-phase17-prr-blocked-alarm"),
    )
