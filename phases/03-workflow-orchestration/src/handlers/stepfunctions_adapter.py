"""AWS Step Functions boto3 adapter for LocalStack and AWS Sandbox alignment."""

import json
from typing import Any

import boto3
from config.settings import DEFAULT_ASL_PATH, WorkflowSettings


def load_asl_definition(settings: WorkflowSettings | None = None) -> dict[str, Any]:
    """Load and validate the canonical Phase 03 Amazon States Language file."""
    del settings
    raw = DEFAULT_ASL_PATH.read_text(encoding="utf-8")
    parsed: dict[str, Any] = json.loads(raw)
    if "StartAt" not in parsed or "States" not in parsed:
        raise ValueError("Invalid ASL definition: missing StartAt or States")
    return parsed


def create_sfn_client(settings: WorkflowSettings) -> Any:
    """Create a boto3 Step Functions client scoped to LocalStack or AWS."""
    kwargs: dict[str, Any] = {"region_name": settings.aws_region}
    if settings.environment in {"local", "localstack"}:
        kwargs["endpoint_url"] = settings.localstack_endpoint
    return boto3.client("stepfunctions", **kwargs)


def start_aws_execution(
    settings: WorkflowSettings,
    payload: dict[str, Any],
    name: str | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    """Invoke Step Functions start_execution using the configured state machine ARN."""
    if not settings.state_machine_arn:
        raise ValueError("WORKFLOW_STATE_MACHINE_ARN must be configured to invoke Step Functions")
    sfn = client or create_sfn_client(settings)
    params: dict[str, Any] = {
        "stateMachineArn": settings.state_machine_arn,
        "input": json.dumps(payload),
    }
    if name:
        params["name"] = name
    response: dict[str, Any] = sfn.start_execution(**params)
    return response
