"""Opt-in AWS Sandbox integration test for Phase 08 BedrockProviderAdapter."""

from __future__ import annotations

import json
import os

import pytest
from config.settings import load_inference_settings
from providers.base import ProviderInvokeInput
from providers.bedrock_adapter import BedrockProviderAdapter


@pytest.mark.integration
@pytest.mark.aws_sandbox
@pytest.mark.skipif(
    os.getenv("RUN_AWS_SANDBOX_TESTS") != "1",
    reason="Set RUN_AWS_SANDBOX_TESTS=1 with valid AWS credentials and Bedrock model access.",
)
def test_aws_bedrock_sandbox_converse() -> None:
    model_id = os.getenv("BEDROCK_MODEL_ID", "apac.amazon.nova-micro-v1:0")
    cfg = load_inference_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "AWS_DEFAULT_REGION": os.getenv("AWS_DEFAULT_REGION", "ap-south-1"),
            "INF_PROVIDER_BACKEND": "bedrock",
            "INF_BEDROCK_MODEL_MAP": json.dumps({"fast-lite": model_id}),
        }
    )
    spec = cfg.models["fast-lite"]
    adapter = BedrockProviderAdapter(cfg)

    res = adapter.invoke(
        "fast-lite",
        ProviderInvokeInput(
            prompt="Reply with the single word: READY",
            max_tokens=32,
            context_chunks=(),
            request_timeout_ms=5000.0,
        ),
        spec,
    )
    assert res.output_text.strip() != ""
    assert res.prompt_tokens > 0
    assert res.completion_tokens > 0
