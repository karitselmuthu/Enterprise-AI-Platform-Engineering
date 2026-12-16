"""Configuration settings for 08-model-inference-routing."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for 08-model-inference-routing."""

    phase_name: str = "08-model-inference-routing"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
