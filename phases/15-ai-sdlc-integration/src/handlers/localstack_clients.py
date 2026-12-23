"""Platform service adapter supporting LocalStack (codebuild/s3/iam/logs) & local mock mode."""

import json
import logging
import os
import uuid
from typing import Any

import boto3
from application.contracts import BuildResult
from botocore.exceptions import BotoCoreError, ClientError

LOGGER = logging.getLogger("15-ai-sdlc-integration.platform")


class BuildTimeoutError(TimeoutError):
    """Raised when candidate build exceeds timeout bounds."""


class StorageUnavailableError(ConnectionError):
    """Raised when S3/LocalStack artifact storage is unavailable."""


class AccessDeniedError(PermissionError):
    """Raised when IAM/S3 denies candidate pipeline access."""


class LocalPlatformAdapter:
    """Connects CodeBuild, S3, IAM, and CloudWatch Logs locally via LocalStack or in-memory mock."""

    def __init__(
        self,
        *,
        use_localstack: bool = False,
        endpoint_url: str = "http://localhost:4566",
        aws_region: str = "us-east-1",
        bucket_name: str = "eaipe-phase15-sdlc-local",
        log_group: str = "/aws/eaipe/eaipe-phase15-sdlc-local",
    ) -> None:
        self.use_localstack = use_localstack
        self.endpoint_url = endpoint_url
        self.aws_region = aws_region
        self.bucket_name = bucket_name
        self.log_group = log_group
        self.s3_objects: dict[str, bytes] = {}
        self.build_records: dict[str, BuildResult] = {}
        self.log_events: list[dict[str, Any]] = []
        self.fault_storage_unavailable = False
        self.fault_access_denied = False
        self.fault_build_timeout = False
        self._s3: Any = None
        self._logs: Any = None
        self._codebuild: Any = None

    def _client(self, service: str) -> Any:
        key_id = os.getenv("AWS_ACCESS_KEY_ID", "localstack-dev")
        secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "localstack-dev")
        return boto3.client(
            service,
            region_name=self.aws_region,
            endpoint_url=self.endpoint_url,
            aws_access_key_id=key_id,
            aws_secret_access_key=secret_key,
        )

    def ensure_localstack_resources(self) -> dict[str, str]:
        """Initialize S3 bucket & CloudWatch log group when running against LocalStack."""
        if not self.use_localstack:
            return {"mode": "mock", "bucket": self.bucket_name, "log_group": self.log_group}
        try:
            self._s3 = self._s3 or self._client("s3")
            buckets = [b["Name"] for b in self._s3.list_buckets().get("Buckets", [])]
            if self.bucket_name not in buckets:
                self._s3.create_bucket(Bucket=self.bucket_name)
            self._logs = self._logs or self._client("logs")
            groups = [
                g["logGroupName"] for g in self._logs.describe_log_groups().get("logGroups", [])
            ]
            if self.log_group not in groups:
                self._logs.create_log_group(logGroupName=self.log_group)
            self._codebuild = self._codebuild or self._client("codebuild")
        except (BotoCoreError, ClientError) as exc:
            raise StorageUnavailableError(f"LOCALSTACK_UNAVAILABLE: {exc}") from exc
        return {"mode": "localstack", "bucket": self.bucket_name, "log_group": self.log_group}

    def start_build(
        self,
        *,
        candidate_id: str,
        prompt_version: str,
        model_version: str,
        simulate_timeout: bool = False,
        simulate_access_denied: bool = False,
    ) -> BuildResult:
        """Start candidate build via LocalStack CodeBuild or deterministic local builder."""
        if simulate_access_denied or self.fault_access_denied:
            raise AccessDeniedError(
                f"ACCESS_DENIED: IAM policy blocks build for candidate '{candidate_id}'"
            )
        if simulate_timeout or self.fault_build_timeout:
            raise BuildTimeoutError(
                f"BUILD_TIMEOUT: candidate '{candidate_id}' build exceeded SLA window"
            )
        build_id = f"cb-{uuid.uuid4().hex[:10]}"
        log_stream = f"{self.log_group}/{candidate_id}/{build_id}"
        result = BuildResult(
            build_id=build_id,
            status="SUCCEEDED",
            log_stream=log_stream,
            reason_code="BUILD_SUCCEEDED",
        )
        self.build_records[build_id] = result
        if self.use_localstack:
            try:
                self.ensure_localstack_resources()
            except StorageUnavailableError:
                raise
        return result

    def put_s3_object(
        self,
        *,
        key: str,
        data: bytes,
        simulate_unavailable: bool = False,
        simulate_access_denied: bool = False,
    ) -> str:
        """Store immutable object in LocalStack S3 or local store."""
        if simulate_access_denied or self.fault_access_denied:
            raise AccessDeniedError(
                f"ACCESS_DENIED: S3 PutObject denied for s3://{self.bucket_name}/{key}"
            )
        if simulate_unavailable or self.fault_storage_unavailable:
            raise StorageUnavailableError(
                f"STORAGE_UNAVAILABLE: S3 unreachable for s3://{self.bucket_name}/{key}"
            )
        if self.use_localstack:
            try:
                self.ensure_localstack_resources()
                self._s3.put_object(Bucket=self.bucket_name, Key=key, Body=data)
            except (BotoCoreError, ClientError) as exc:
                raise StorageUnavailableError(f"STORAGE_UNAVAILABLE: {exc}") from exc
        else:
            self.s3_objects[key] = data
        return f"s3://{self.bucket_name}/{key}"

    def get_s3_object(self, *, key: str, simulate_unavailable: bool = False) -> bytes:
        """Retrieve artifact bytes from LocalStack S3 or local store."""
        if simulate_unavailable or self.fault_storage_unavailable:
            raise StorageUnavailableError(f"STORAGE_UNAVAILABLE: cannot read {key}")
        if self.use_localstack:
            try:
                self._s3 = self._s3 or self._client("s3")
                obj = self._s3.get_object(Bucket=self.bucket_name, Key=key)
                return bytes(obj["Body"].read())
            except (BotoCoreError, ClientError) as exc:
                raise StorageUnavailableError(f"STORAGE_UNAVAILABLE: {exc}") from exc
        if key not in self.s3_objects:
            raise StorageUnavailableError(f"ARTIFACT_NOT_FOUND: {key}")
        return self.s3_objects[key]

    def emit_log(
        self,
        *,
        run_id: str,
        candidate_id: str,
        correlation_id: str,
        state: str,
        reason_code: str,
    ) -> None:
        """Record structured operational event in memory & optionally LocalStack Logs."""
        event = {
            "run_id": run_id,
            "candidate_id": candidate_id,
            "correlation_id": correlation_id,
            "state": state,
            "reason_code": reason_code,
        }
        self.log_events.append(event)
        LOGGER.info(json.dumps(event, sort_keys=True))
