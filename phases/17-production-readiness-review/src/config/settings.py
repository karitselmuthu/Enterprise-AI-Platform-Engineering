"""Configuration settings for 17-production-readiness-review."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for 17-production-readiness-review."""

    phase_name: str = "17-production-readiness-review"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
