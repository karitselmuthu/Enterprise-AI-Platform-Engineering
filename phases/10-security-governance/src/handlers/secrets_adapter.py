"""Secrets Manager & KMS adapter supporting in-memory and LocalStack AWS SDK modes."""

from typing import Literal

import boto3
from botocore.exceptions import BotoCoreError, ClientError


class SecretBackendUnavailableError(RuntimeError):
    """Raised when Secrets Manager or KMS backend is unavailable."""


class SecretNotFoundError(KeyError):
    """Raised when a governed secret key does not exist."""


def _mask_secret(raw_value: str) -> str:
    if len(raw_value) <= 4:
        return "****"
    return f"{'*' * (len(raw_value) - 4)}{raw_value[-4:]}"


class SecretsAndKmsAdapter:
    """Scoped secret retrieval adapter paired with KMS key alias governance."""

    def __init__(
        self,
        *,
        kms_key_alias: str,
        secret_prefix: str,
        backend_mode: Literal["memory", "localstack"] = "memory",
        aws_region: str = "us-east-1",
        localstack_endpoint: str = "http://localhost:4566",
    ) -> None:
        self.kms_key_alias = kms_key_alias
        self.secret_prefix = secret_prefix
        self.backend_mode: Literal["memory", "localstack"] = (
            "localstack" if backend_mode == "localstack" else "memory"
        )
        self.aws_region = aws_region
        self.localstack_endpoint = localstack_endpoint
        self.outage = False
        self._store: dict[str, str] = {
            f"{secret_prefix}/service-token": "eaipe_sec_demo_service_9842",
            f"{secret_prefix}/db-credential": "eaipe_sec_demo_db_4410",
        }

    def put_secret(self, name: str, value: str) -> None:
        """Register or update a synthetic secret in the configured backend."""
        if not name.startswith(self.secret_prefix):
            raise ValueError(f"Secret path must remain within prefix {self.secret_prefix}")
        self._store[name] = value

    def get_secret(self, name: str) -> tuple[str, int, Literal["memory", "localstack"]]:
        """Return masked value, plaintext length, and backend source; fail closed on outage."""
        if self.outage:
            raise SecretBackendUnavailableError("Secrets Manager / KMS backend unavailable")

        if self.backend_mode == "localstack":
            try:
                sm = boto3.client(
                    "secretsmanager",
                    region_name=self.aws_region,
                    endpoint_url=self.localstack_endpoint,
                    aws_access_key_id="test",
                    aws_secret_access_key="test",  # noqa: S106
                )
                kms = boto3.client(
                    "kms",
                    region_name=self.aws_region,
                    endpoint_url=self.localstack_endpoint,
                    aws_access_key_id="test",
                    aws_secret_access_key="test",  # noqa: S106
                )
                kms.describe_key(KeyId=self.kms_key_alias)
                resp = sm.get_secret_value(SecretId=name)
                secret_str = str(resp.get("SecretString", ""))
                return _mask_secret(secret_str), len(secret_str), "localstack"
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code == "ResourceNotFoundException":
                    raise SecretNotFoundError(f"Secret not found: {name}") from exc
                raise SecretBackendUnavailableError(str(exc)) from exc
            except BotoCoreError as exc:
                raise SecretBackendUnavailableError(str(exc)) from exc

        if name not in self._store:
            raise SecretNotFoundError(f"Secret not found: {name}")
        secret_str = self._store[name]
        return _mask_secret(secret_str), len(secret_str), "memory"
