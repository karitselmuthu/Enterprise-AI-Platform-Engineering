"""AWS Bedrock Runtime adapter skeleton reserved for AWS Sandbox validation."""

import json
from typing import Any

import boto3
from config.settings import InferenceSettings, ModelSpec

from providers.base import ProviderError, ProviderInvokeInput, ProviderRawResult


class BedrockProviderAdapter:
    """Thin adapter encapsulating boto3 bedrock-runtime Converse/Invoke calls."""

    def __init__(self, settings: InferenceSettings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client

    def is_model_available(self, model_id: str) -> bool:
        return bool(model_id) and self._settings.environment == "aws"

    def invoke(
        self, model_id: str, payload: ProviderInvokeInput, spec: ModelSpec
    ) -> ProviderRawResult:
        bedrock = self._client or boto3.client(
            "bedrock-runtime", region_name=self._settings.aws_region
        )
        try:
            response = bedrock.converse(
                modelId=spec.version,
                messages=[{"role": "user", "content": [{"text": payload.prompt}]}],
                inferenceConfig={"maxTokens": payload.max_tokens},
            )
            usage = response.get("usage", {})
            text = response["output"]["message"]["content"][0]["text"]
            return ProviderRawResult(
                output_text=str(text),
                prompt_tokens=int(usage.get("inputTokens", 0)),
                completion_tokens=int(usage.get("outputTokens", 0)),
            )
        except Exception as exc:  # pragma: no cover - live AWS sandbox path
            msg = f"Bedrock invoke error for {model_id}: {json.dumps(str(exc))}"
            raise ProviderError(503, "BEDROCK_INVOKE_FAILED", msg) from exc
