"""AWS Bedrock Runtime adapter conforming to ModelProvider."""

from threading import Lock
from typing import Any

import boto3
from application.models import FaultMode
from botocore.config import Config
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)
from config.settings import InferenceSettings, ModelSpec

from providers.base import ProviderError, ProviderInvokeInput, ProviderRawResult


class BedrockProviderAdapter:
    """Adapter encapsulating boto3 bedrock-runtime Converse API calls."""

    def __init__(self, settings: InferenceSettings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client
        self._lock = Lock()
        self._faults: dict[str, FaultMode] = {mid: "ok" for mid in settings.models}

    def set_fault_mode(self, model_id: str, mode: FaultMode) -> None:
        with self._lock:
            self._faults[model_id] = mode

    def get_fault_mode(self, model_id: str) -> FaultMode:
        with self._lock:
            return self._faults.get(model_id, "ok")

    def is_model_available(self, model_id: str) -> bool:
        if not model_id:
            return False
        if self.get_fault_mode(model_id) != "ok":
            return False
        return (
            self._client is not None
            or self._settings.environment == "aws"
            or self._settings.provider_backend == "bedrock"
        )

    def _bedrock(self) -> Any:
        if self._client is not None:
            return self._client
        config = Config(retries={"max_attempts": 5, "mode": "adaptive"})
        self._client = boto3.client(
            "bedrock-runtime",
            region_name=self._settings.aws_region,
            config=config,
        )
        return self._client

    @staticmethod
    def _map_client_error(model_id: str, exc: ClientError) -> ProviderError:
        err = exc.response.get("Error", {})
        meta = exc.response.get("ResponseMetadata", {})
        code = str(err.get("Code", ""))
        message = str(err.get("Message", exc))
        http_status = int(meta.get("HTTPStatusCode", 503))

        if (
            code in {"ThrottlingException", "TooManyRequestsException", "LimitExceededException"}
            or http_status == 429
        ):
            return ProviderError(
                429, "PROVIDER_THROTTLED", f"Bedrock throttled '{model_id}': {message}"
            )
        if (
            code in {"ModelTimeoutException", "RequestTimeout", "TimeoutError"}
            or http_status == 504
        ):
            return ProviderError(
                504, "PROVIDER_TIMEOUT", f"Bedrock timed out for '{model_id}': {message}"
            )
        if code == "ValidationException":
            return ProviderError(
                422, "PROVIDER_VALIDATION_ERROR", f"Bedrock validation error: {message}"
            )
        return ProviderError(
            503,
            "PROVIDER_UNAVAILABLE",
            f"Bedrock unavailable for '{model_id}' ({code or http_status}): {message}",
        )

    @staticmethod
    def _is_placeholder_alias(candidate: str) -> bool:
        val = candidate.strip()
        if not val or "@" in val:
            return True
        lowered = val.lower()
        return lowered.startswith(("mock-", "fast-lite", "balanced-std", "reasoning-pro"))

    def resolve_bedrock_model_id(self, model_id: str, spec: ModelSpec) -> str:
        """Resolve logical model aliases to a configured AWS Bedrock model/profile ID."""
        candidate = (
            self._settings.bedrock_model_map.get(model_id)
            or self._settings.bedrock_model_map.get(spec.version)
            or spec.bedrock_model_id
            or spec.version
        )
        if self._is_placeholder_alias(candidate):
            raise ProviderError(
                422,
                "UNRESOLVED_BEDROCK_MODEL_ID",
                f"Logical alias '{model_id}' ('{candidate}') is a placeholder; configure "
                "INF_BEDROCK_MODEL_MAP or ModelSpec.bedrock_model_id with a valid Bedrock ID.",
            )
        return candidate

    def invoke(
        self, model_id: str, payload: ProviderInvokeInput, spec: ModelSpec
    ) -> ProviderRawResult:
        mode = self.get_fault_mode(model_id)
        if mode == "unavailable":
            raise ProviderError(503, "PROVIDER_UNAVAILABLE", f"Model '{model_id}' is unavailable")
        if mode == "throttled":
            raise ProviderError(429, "PROVIDER_THROTTLED", f"Model '{model_id}' rate-limited")
        if mode == "timeout":
            raise ProviderError(
                504,
                "PROVIDER_TIMEOUT",
                f"Model '{model_id}' exceeded {min(spec.timeout_ms, payload.request_timeout_ms)}ms",
            )
        if mode == "malformed":
            raise ProviderError(
                502,
                "MALFORMED_MODEL_OUTPUT",
                f"Model '{model_id}' returned unparseable completion JSON",
            )

        resolved_model_id = self.resolve_bedrock_model_id(model_id, spec)
        converse_kwargs: dict[str, Any] = {
            "modelId": resolved_model_id,
            "messages": [{"role": "user", "content": [{"text": payload.prompt}]}],
            "inferenceConfig": {"maxTokens": payload.max_tokens},
        }
        if payload.context_chunks:
            converse_kwargs["system"] = [
                {
                    "text": "Use only the provided grounded context:\n"
                    + "\n".join(payload.context_chunks)
                }
            ]

        try:
            response = self._bedrock().converse(**converse_kwargs)
        except ClientError as exc:
            raise self._map_client_error(model_id, exc) from exc
        except (ReadTimeoutError, ConnectTimeoutError) as exc:
            raise ProviderError(
                504, "PROVIDER_TIMEOUT", f"Bedrock request timed out for '{model_id}': {exc}"
            ) from exc
        except (EndpointConnectionError, BotoCoreError) as exc:
            raise ProviderError(
                503, "PROVIDER_UNAVAILABLE", f"Bedrock connection error for '{model_id}': {exc}"
            ) from exc

        try:
            blocks = response["output"]["message"]["content"]
            texts = [str(b["text"]) for b in blocks if isinstance(b, dict) and "text" in b]
            if not texts:
                raise KeyError("No text content block in Bedrock Converse response")
            usage = response.get("usage", {})
            return ProviderRawResult(
                output_text="\n".join(texts),
                prompt_tokens=int(usage.get("inputTokens", 0)),
                completion_tokens=int(usage.get("outputTokens", 0)),
            )
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(
                502,
                "MALFORMED_MODEL_OUTPUT",
                f"Malformed Bedrock Converse response for '{model_id}': {exc}",
            ) from exc
