"""SSM config and DynamoDB origin helper aligned with Phase 06 LocalStack services."""

from typing import Any

import boto3
from config.settings import CacheSettings


def fetch_ttl_from_ssm(
    settings: CacheSettings,
    param_name: str = "/eaipe/phase06/default_ttl_seconds",
    client: Any | None = None,
) -> float:
    """Read cache TTL override from AWS SSM Parameter Store (not a cache itself)."""
    endpoint = (
        settings.localstack_endpoint if settings.environment in {"local", "localstack"} else None
    )
    ssm = client or boto3.client(
        "ssm",
        region_name=settings.aws_region,
        endpoint_url=endpoint,
    )
    resp = ssm.get_parameter(Name=param_name)
    return float(resp["Parameter"]["Value"])
