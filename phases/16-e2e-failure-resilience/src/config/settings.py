"""Configuration settings for 16-e2e-failure-resilience."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for Phase 16 End-to-End Failure & Resilience."""

    phase_name: str = "16-e2e-failure-resilience"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
    use_localstack: bool = os.getenv("USE_LOCALSTACK", "false").lower() == "true"
    use_aws: bool = os.getenv("USE_AWS", "false").lower() == "true"
    allow_fault_injection: bool = os.getenv("ALLOW_FAULT_INJECTION", "false").lower() == "true"
    max_task_retries: int = int(os.getenv("MAX_TASK_RETRIES", "2"))
    state_table_name: str = os.getenv("RESILIENCE_DDB_TABLE", "eaipe-phase16-resilience-state")
    artifacts_bucket: str = os.getenv(
        "RESILIENCE_S3_BUCKET", "eaipe-phase16-resilience-artifacts"
    )
    log_group_name: str = os.getenv(
        "RESILIENCE_LOG_GROUP", "/aws/eaipe/eaipe-phase16-resilience"
    )
    state_machine_arn: str = os.getenv("RESILIENCE_SFN_ARN", "")


def load_resilience_settings() -> PhaseSettings:
    """Load current environment variables into an immutable PhaseSettings snapshot."""
    return PhaseSettings(
        environment=os.getenv("PLATFORM_ENV", "local"),
        aws_region=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
        use_localstack=os.getenv("USE_LOCALSTACK", "false").lower() == "true",
        use_aws=os.getenv("USE_AWS", "false").lower() == "true",
        allow_fault_injection=os.getenv("ALLOW_FAULT_INJECTION", "false").lower() == "true",
        max_task_retries=int(os.getenv("MAX_TASK_RETRIES", "2")),
        state_table_name=os.getenv("RESILIENCE_DDB_TABLE", "eaipe-phase16-resilience-state"),
        artifacts_bucket=os.getenv(
            "RESILIENCE_S3_BUCKET", "eaipe-phase16-resilience-artifacts"
        ),
        log_group_name=os.getenv("RESILIENCE_LOG_GROUP", "/aws/eaipe/eaipe-phase16-resilience"),
        state_machine_arn=os.getenv("RESILIENCE_SFN_ARN", ""),
    )
