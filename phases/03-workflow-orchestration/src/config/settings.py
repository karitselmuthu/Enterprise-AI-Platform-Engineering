"""Configuration settings for 03-workflow-orchestration."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for 03-workflow-orchestration."""

    phase_name: str = "03-workflow-orchestration"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
