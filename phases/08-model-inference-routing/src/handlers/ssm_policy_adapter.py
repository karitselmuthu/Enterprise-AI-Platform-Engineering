"""SSM routing-policy helper aligned with Phase 08 LocalStack services (ssm, logs)."""

from typing import Any

import boto3
from config.settings import InferenceSettings


def fetch_routing_primary_override(
    settings: InferenceSettings,
    task_class: str,
    client: Any | None = None,
) -> str:
    """Read dynamic primary-model override for a task_class from AWS SSM Parameter Store."""
    is_local = settings.environment in {"local", "localstack"}
    endpoint = settings.localstack_endpoint if is_local else None
    ssm = client or boto3.client("ssm", region_name=settings.aws_region, endpoint_url=endpoint)
    param_name = f"/eaipe/phase08/routes/{task_class}/primary"
    resp = ssm.get_parameter(Name=param_name)
    return str(resp["Parameter"]["Value"]).strip()
