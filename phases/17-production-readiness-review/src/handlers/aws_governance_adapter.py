"""AWS Governance adapter covering CloudWatch, IAM, Budgets, and CloudWatch Logs."""

import json
import os
from datetime import UTC, datetime
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import PhaseSettings
from platform_shared.logging import get_logger

LOGGER = get_logger("17-production-readiness-review.governance")
REDACT_KEYS = frozenset({"authorization", "token", "secret", "password", "aws_secret_access_key"})


class TelemetryUnavailableError(ConnectionError):
    """Raised when CloudWatch Logs or Metric publishing fails."""


class BudgetUnavailableError(ConnectionError):
    """Raised when AWS Budgets verification is unavailable."""


class GovernanceAccessDeniedError(PermissionError):
    """Raised when IAM blocks PRR audit or sign-off operations."""


def _scrub(data: Any) -> Any:
    if isinstance(data, dict):
        return {
            k: ("[REDACTED]" if str(k).lower() in REDACT_KEYS else _scrub(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_scrub(v) for v in data]
    return data


class GovernanceAwsAdapter:
    """Connects CloudWatch, IAM, Budgets, and Logs across mock, LocalStack, and AWS."""

    def __init__(self, settings: PhaseSettings) -> None:
        self.settings = settings
        self.audit_logs: list[dict[str, Any]] = []
        self.metrics_emitted: list[dict[str, Any]] = []
        self.fault_cloudwatch_down = False
        self.fault_iam_denied = False
        self.fault_budget_unavailable = False
        self.fault_unclean_sandbox = False
        self._clients: dict[str, Any] = {}

    def _client(self, service: str) -> Any:
        if service in self._clients:
            return self._clients[service]
        kwargs: dict[str, Any] = {"region_name": self.settings.aws_region}
        if self.settings.use_localstack and not self.settings.use_aws:
            kwargs["endpoint_url"] = self.settings.localstack_endpoint
            kwargs["aws_access_key_id"] = os.getenv("AWS_ACCESS_KEY_ID", "test")
            kwargs["aws_secret_access_key"] = os.getenv("AWS_SECRET_ACCESS_KEY", "test")
        client = boto3.client(service, **kwargs)
        self._clients[service] = client
        return client

    def clear_faults(self) -> None:
        """Reset all test-only fault toggles cleanly."""
        self.fault_cloudwatch_down = False
        self.fault_iam_denied = False
        self.fault_budget_unavailable = False
        self.fault_unclean_sandbox = False

    def verify_budget_control(self, *, requested_budget_usd: float) -> dict[str, Any]:
        """Verify AWS Budget ceiling posture (advisory alert limit check)."""
        if self.fault_iam_denied:
            raise GovernanceAccessDeniedError("ACCESS_DENIED: budgets:DescribeBudget denied")
        if self.fault_budget_unavailable:
            raise BudgetUnavailableError(
                "BUDGET_UNAVAILABLE: cannot read AWS Budgets configuration"
            )
        within_ceiling = requested_budget_usd <= self.settings.monthly_budget_limit_usd
        return {
            "budget_limit_usd": self.settings.monthly_budget_limit_usd,
            "requested_budget_usd": requested_budget_usd,
            "within_ceiling": within_ceiling,
            "advisory_only": True,
        }

    def publish_readiness_metric(
        self,
        *,
        verdict: str,
        score: float,
        blocking_count: int,
    ) -> None:
        """Publish CloudWatch metric summary for PRR alarm visibility."""
        if self.fault_cloudwatch_down:
            raise TelemetryUnavailableError("CLOUDWATCH_UNAVAILABLE: PutMetricData failed")
        metric = {
            "namespace": "EAIPE/PRR",
            "metric": "ReadinessBlockedCount",
            "value": float(blocking_count),
            "score": score,
            "verdict": verdict,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        if self.settings.use_aws or self.settings.use_localstack:
            try:
                cw = self._client("cloudwatch")
                cw.put_metric_data(
                    Namespace="EAIPE/PRR",
                    MetricData=[
                        {
                            "MetricName": "ReadinessBlockedCount",
                            "Value": float(blocking_count),
                            "Unit": "Count",
                        }
                    ],
                )
            except (ClientError, BotoCoreError) as exc:
                raise TelemetryUnavailableError(f"CLOUDWATCH_UNAVAILABLE: {exc}") from exc
        self.metrics_emitted.append(metric)

    def emit_audit_log(
        self,
        *,
        event_type: str,
        correlation_id: str,
        verdict: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Emit sanitized structured PRR audit record to CloudWatch Logs / local buffer."""
        if self.fault_iam_denied:
            raise GovernanceAccessDeniedError("ACCESS_DENIED: logs:PutLogEvents denied")
        if self.fault_cloudwatch_down:
            raise TelemetryUnavailableError("LOGS_UNAVAILABLE: CloudWatch Logs unreachable")
        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "correlation_id": correlation_id,
            "verdict": verdict,
            "log_group": self.settings.log_group_name,
            "details": _scrub(details or {}),
        }
        self.audit_logs.append(entry)
        LOGGER.info(json.dumps(entry, sort_keys=True))
        return entry
