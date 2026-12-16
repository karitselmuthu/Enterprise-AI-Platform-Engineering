"""Configuration settings for 09-agent-runtime-tools."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class PhaseSettings:
    """Environment-aware configuration for 09-agent-runtime-tools."""

    phase_name: str = "09-agent-runtime-tools"
    environment: str = os.getenv("PLATFORM_ENV", "local")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    localstack_endpoint: str = os.getenv("LOCALSTACK_ENDPOINT", "http://localhost:4566")
