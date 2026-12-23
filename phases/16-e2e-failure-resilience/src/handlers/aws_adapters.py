"""DynamoDB, S3, Step Functions, and CloudWatch Logs adapters for Phase 16."""

import hashlib
import json
import os
from datetime import UTC, datetime
from typing import Any

import boto3
from application.contracts import ExecutionRecord
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import PhaseSettings
from platform_shared.logging import get_logger

LOGGER = get_logger("16-e2e-failure-resilience.adapter")

REDACT_KEYS = frozenset({"authorization", "token", "secret", "password", "aws_secret_access_key"})


class TransientTaskError(RuntimeError):
    """Retryable compute/pipeline error caught by Step Functions Retry policy."""


class TransientStorageError(RuntimeError):
    """Retryable S3 storage blip before permanent failure."""


class StorageUnavailableError(ConnectionError):
    """Raised when S3 artifact persistence fails or storage backend is offline."""


class DynamoDbUnavailableError(ConnectionError):
    """Raised when DynamoDB state/idempotency storage is unavailable."""


class AccessDeniedError(PermissionError):
    """Non-retryable IAM/authorization failure."""


class InterruptedExecutionError(RuntimeError):
    """Raised after checkpoint write to simulate mid-workflow interruption."""


class DuplicateIdempotencyError(ValueError):
    """Raised when an idempotency_key is already claimed."""

    def __init__(self, message: str, *, existing: ExecutionRecord, conflict: bool) -> None:
        super().__init__(message)
        self.existing = existing
        self.conflict = conflict


def _scrub_sensitive(data: Any) -> Any:
    if isinstance(data, dict):
        return {
            k: ("[REDACTED]" if str(k).lower() in REDACT_KEYS else _scrub_sensitive(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_scrub_sensitive(v) for v in data]
    return data


def compute_payload_sha256(payload: dict[str, Any]) -> str:
    """Compute canonical SHA-256 digest of a request payload."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ResilienceAwsAdapter:
    """Unified adapter for mock, LocalStack, and real AWS (ap-south-1) dependencies."""

    def __init__(self, settings: PhaseSettings) -> None:
        self.settings = settings
        self.records_by_id: dict[str, ExecutionRecord] = {}
        self.id_by_idempotency: dict[str, str] = {}
        self.s3_objects: dict[str, bytes] = {}
        self.log_events: list[dict[str, Any]] = []
        self.fault_s3_down = False
        self.fault_dynamodb_down = False
        self.fault_task_transient = False
        self.fault_access_denied = False
        self._clients: dict[str, Any] = {}

    def _boto_client(self, service: str) -> Any:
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
        """Reset all adapter-level test fault toggles safely."""
        self.fault_s3_down = False
        self.fault_dynamodb_down = False
        self.fault_task_transient = False
        self.fault_access_denied = False

    def reserve_idempotency(
        self,
        *,
        record: ExecutionRecord,
    ) -> ExecutionRecord:
        """Atomically claim idempotency_key in DynamoDB/store or raise DuplicateIdempotencyError."""
        if self.fault_dynamodb_down:
            raise DynamoDbUnavailableError(
                "DYNAMODB_UNAVAILABLE: cannot acquire idempotency lock"
            )
        existing_id = self.id_by_idempotency.get(record.idempotency_key)
        if existing_id and existing_id in self.records_by_id:
            existing = self.records_by_id[existing_id]
            conflict = (
                existing.payload_sha256 != record.payload_sha256
                or existing.state in {"SUBMITTED", "VALIDATING", "EXECUTING", "PERSISTING_ARTIFACT"}
            )
            raise DuplicateIdempotencyError(
                f"Duplicate idempotency_key '{record.idempotency_key}'",
                existing=existing,
                conflict=conflict,
            )
        if self.settings.use_localstack or self.settings.use_aws:
            self._ddb_put(record, conditional=True)
        self.id_by_idempotency[record.idempotency_key] = record.execution_id
        self.records_by_id[record.execution_id] = record
        return record

    def save_execution(self, record: ExecutionRecord) -> ExecutionRecord:
        """Persist updated execution state and checkpoint into DynamoDB/store."""
        if self.fault_dynamodb_down:
            raise DynamoDbUnavailableError("DYNAMODB_UNAVAILABLE: cannot save execution state")
        record.updated_at = datetime.now(UTC)
        if self.settings.use_localstack or self.settings.use_aws:
            self._ddb_put(record, conditional=False)
        self.records_by_id[record.execution_id] = record
        self.id_by_idempotency[record.idempotency_key] = record.execution_id
        return record

    def get_execution(self, execution_id: str) -> ExecutionRecord | None:
        if self.fault_dynamodb_down:
            raise DynamoDbUnavailableError("DYNAMODB_UNAVAILABLE: cannot query execution state")
        return self.records_by_id.get(execution_id)

    def _ddb_put(self, record: ExecutionRecord, *, conditional: bool) -> None:
        ddb = self._boto_client("dynamodb")
        item = {
            "idempotency_key": {"S": record.idempotency_key},
            "execution_id": {"S": record.execution_id},
            "candidate_id": {"S": record.candidate_id},
            "state": {"S": record.state},
            "payload_sha256": {"S": record.payload_sha256},
            "correlation_id": {"S": record.correlation_id},
            "reason_code": {"S": record.reason_code},
            "record_json": {"S": record.model_dump_json()},
        }
        try:
            params: dict[str, Any] = {
                "TableName": self.settings.state_table_name,
                "Item": item,
            }
            if conditional:
                params["ConditionExpression"] = "attribute_not_exists(idempotency_key)"
            ddb.put_item(**params)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code == "ConditionalCheckFailedException":
                existing = self.records_by_id.get(
                    self.id_by_idempotency.get(record.idempotency_key, "")
                )
                if existing is not None:
                    raise DuplicateIdempotencyError(
                        f"DynamoDB conditional lock rejected '{record.idempotency_key}'",
                        existing=existing,
                        conflict=existing.payload_sha256 != record.payload_sha256,
                    ) from exc
            if code in {"AccessDenied", "AccessDeniedException"}:
                raise AccessDeniedError(f"IAM denied DynamoDB PutItem: {exc}") from exc
            raise DynamoDbUnavailableError(f"DYNAMODB_ERROR: {exc}") from exc
        except BotoCoreError as exc:
            raise DynamoDbUnavailableError(f"DYNAMODB_UNAVAILABLE: {exc}") from exc

    def put_artifact(
        self,
        *,
        key: str,
        payload: dict[str, Any],
        simulate_storage_failure: bool = False,
        simulate_access_denied: bool = False,
    ) -> tuple[str, str]:
        """Write immutable JSON artifact + SHA-256 to S3/store."""
        if simulate_access_denied or self.fault_access_denied:
            raise AccessDeniedError(
                f"ACCESS_DENIED: S3 PutObject denied on s3://{self.settings.artifacts_bucket}/{key}"
            )
        if simulate_storage_failure or self.fault_s3_down:
            raise StorageUnavailableError(
                f"ARTIFACT_STORAGE_FAILURE: S3 unavailable for s3://{self.settings.artifacts_bucket}/{key}"
            )
        raw = json.dumps(payload, sort_keys=True, indent=2).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        if self.settings.use_localstack or self.settings.use_aws:
            s3 = self._boto_client("s3")
            try:
                s3.put_object(
                    Bucket=self.settings.artifacts_bucket,
                    Key=key,
                    Body=raw,
                    ContentType="application/json",
                    Metadata={"sha256": digest},
                )
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code in {"AccessDenied", "AccessDeniedException"}:
                    raise AccessDeniedError(f"ACCESS_DENIED: {exc}") from exc
                raise StorageUnavailableError(f"ARTIFACT_STORAGE_FAILURE: {exc}") from exc
            except BotoCoreError as exc:
                raise StorageUnavailableError(f"ARTIFACT_STORAGE_FAILURE: {exc}") from exc
        self.s3_objects[key] = raw
        return f"s3://{self.settings.artifacts_bucket}/{key}", digest

    def artifact_exists(self, key: str) -> bool:
        return key in self.s3_objects

    def emit_log(
        self,
        *,
        execution_id: str,
        correlation_id: str,
        idempotency_key: str,
        step: str,
        state: str,
        reason_code: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Emit structured redacted JSON log to CloudWatch buffer and logger."""
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "execution_id": execution_id,
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
            "step": step,
            "state": state,
            "reason_code": reason_code,
            "details": _scrub_sensitive(details or {}),
        }
        self.log_events.append(event)
        LOGGER.info(json.dumps(event, sort_keys=True))
        return event
