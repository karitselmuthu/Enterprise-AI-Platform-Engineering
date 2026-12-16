"""Configuration settings for 01-api-gateway-ingress."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for 01-api-gateway-ingress."""

    phase_name: str = "01-api-gateway-ingress"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
