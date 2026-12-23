"""Deterministic contract tests for Phase 08 BedrockProviderAdapter and wiring."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from application.main import create_inference_app
from botocore.exceptions import ClientError, ReadTimeoutError
from config.settings import InferenceConfigError, load_inference_settings
from fastapi.testclient import TestClient
from providers.base import ProviderError, ProviderInvokeInput
from providers.bedrock_adapter import BedrockProviderAdapter
from providers.mock_provider import MockModelProvider


def _client_error(code: str, http_status: int, message: str = "boom") -> ClientError:
    return ClientError(
        {
            "Error": {"Code": code, "Message": message},
            "ResponseMetadata": {"HTTPStatusCode": http_status},
        },
        "Converse",
    )


@pytest.mark.unit
def test_inference_settings_provider_backend_validation() -> None:
    default_cfg = load_inference_settings(env_overrides={})
    assert default_cfg.provider_backend == "mock"

    bedrock_cfg = load_inference_settings(env_overrides={"INF_PROVIDER_BACKEND": "bedrock"})
    assert bedrock_cfg.provider_backend == "bedrock"

    with pytest.raises(InferenceConfigError):
        load_inference_settings(env_overrides={"INF_PROVIDER_BACKEND": "openai"})


@pytest.mark.unit
def test_bedrock_adapter_rejects_unresolved_placeholder_aliases() -> None:
    cfg = load_inference_settings(
        env_overrides={"PLATFORM_ENV": "aws", "INF_PROVIDER_BACKEND": "bedrock"}
    )
    mock_br = MagicMock()
    adapter = BedrockProviderAdapter(cfg, client=mock_br)

    for alias in ("fast-lite", "balanced-std", "reasoning-pro"):
        with pytest.raises(ProviderError) as err:
            adapter.invoke(
                alias,
                ProviderInvokeInput("hello", 64, (), 250.0),
                cfg.models[alias],
            )
        assert err.value.status_code == 422
        assert err.value.error_code == "UNRESOLVED_BEDROCK_MODEL_ID"

    mock_br.converse.assert_not_called()


@pytest.mark.unit
def test_bedrock_adapter_fault_modes_and_error_mapping() -> None:
    cfg = load_inference_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "INF_PROVIDER_BACKEND": "bedrock",
            "INF_BEDROCK_MODEL_MAP": json.dumps(
                {
                    "fast-lite": "apac.amazon.nova-micro-v1:0",
                    "balanced-std": "anthropic.claude-haiku-4-5-20251001-v1:0",
                }
            ),
        }
    )
    spec = cfg.models["balanced-std"]
    mock_br = MagicMock()
    adapter = BedrockProviderAdapter(cfg, client=mock_br)

    assert adapter.get_fault_mode("balanced-std") == "ok"
    assert adapter.is_model_available("balanced-std") is True

    # Injected fault mode toggles
    adapter.set_fault_mode("balanced-std", "throttled")
    assert adapter.is_model_available("balanced-std") is False
    with pytest.raises(ProviderError) as err_t:
        adapter.invoke("balanced-std", ProviderInvokeInput("hi", 64, (), 250.0), spec)
    assert err_t.value.status_code == 429
    adapter.set_fault_mode("balanced-std", "ok")

    # Context chunks populate Converse system prompt and explicit maxTokens
    mock_br.converse.return_value = {
        "output": {"message": {"content": [{"text": "Grounded answer"}]}},
        "usage": {"inputTokens": 30, "outputTokens": 10},
    }
    res = adapter.invoke(
        "balanced-std",
        ProviderInvokeInput("Summarize", 128, ("chunk-1",), 250.0),
        spec,
    )
    assert res.output_text == "Grounded answer"
    assert res.prompt_tokens == 30
    assert res.completion_tokens == 10
    call_kwargs = mock_br.converse.call_args.kwargs
    assert call_kwargs["modelId"] == "anthropic.claude-haiku-4-5-20251001-v1:0"
    assert call_kwargs["inferenceConfig"]["maxTokens"] == 128
    assert "chunk-1" in call_kwargs["system"][0]["text"]

    # Real Nova Micro alias resolves cleanly via configured model map
    fast_res = adapter.invoke(
        "fast-lite",
        ProviderInvokeInput("Ping", 32, (), 150.0),
        cfg.models["fast-lite"],
    )
    assert fast_res.output_text == "Grounded answer"
    assert mock_br.converse.call_args.kwargs["modelId"] == "apac.amazon.nova-micro-v1:0"

    # ClientError -> retryable ProviderError(429/503/504)
    for exc, expected_status in [
        (_client_error("ThrottlingException", 429), 429),
        (_client_error("ServiceUnavailableException", 503), 503),
        (_client_error("ModelTimeoutException", 504), 504),
        (_client_error("ValidationException", 400), 422),
        (ReadTimeoutError(endpoint_url="https://bedrock-runtime.us-east-1.amazonaws.com"), 504),
    ]:
        mock_br.converse.side_effect = exc
        with pytest.raises(ProviderError) as mapped:
            adapter.invoke("balanced-std", ProviderInvokeInput("hi", 64, (), 250.0), spec)
        assert mapped.value.status_code == expected_status

    # Malformed Converse payload -> 502
    mock_br.converse.side_effect = None
    mock_br.converse.return_value = {"output": {"message": {"content": []}}}
    with pytest.raises(ProviderError) as mal:
        adapter.invoke("balanced-std", ProviderInvokeInput("hi", 64, (), 250.0), spec)
    assert mal.value.status_code == 502


@pytest.mark.unit
def test_bedrock_wiring_in_main_with_router_fallback_and_telemetry() -> None:
    default_app = create_inference_app(load_inference_settings(env_overrides={}))
    assert isinstance(default_app.state.container.provider, MockModelProvider)

    cfg = load_inference_settings(
        env_overrides={"PLATFORM_ENV": "aws", "INF_PROVIDER_BACKEND": "bedrock"}
    )
    # Give primary reasoning-pro and fallback balanced-std distinct valid Bedrock IDs
    models = dict(cfg.models)
    models["reasoning-pro"] = replace(
        models["reasoning-pro"], bedrock_model_id="anthropic.claude-sonnet-4-20250514-v1:0"
    )
    models["balanced-std"] = replace(
        models["balanced-std"], bedrock_model_id="apac.amazon.nova-micro-v1:0"
    )
    cfg = replace(cfg, models=models)

    mock_br = MagicMock()

    def _converse(**kwargs: Any) -> dict[str, Any]:
        if kwargs["modelId"] == "anthropic.claude-sonnet-4-20250514-v1:0":
            raise _client_error("ThrottlingException", 429, "rate limit")
        return {
            "output": {"message": {"content": [{"text": "Fallback Bedrock answer"}]}},
            "usage": {"inputTokens": 50, "outputTokens": 20},
        }

    mock_br.converse.side_effect = _converse

    with patch("providers.bedrock_adapter.boto3.client", return_value=mock_br):
        app = create_inference_app(cfg)
        assert isinstance(app.state.container.provider, BedrockProviderAdapter)

        client = TestClient(app)
        assert client.get("/ready").status_code == 200

        resp = client.post(
            "/inference/complete",
            json={
                "tenant_id": "acme-fin",
                "task_class": "reasoning",
                "prompt": "Compare SLA tiers.",
                "allow_fallback": True,
                "max_tokens": 256,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["requested_model"] == "reasoning-pro"
        assert body["routed_model"] == "balanced-std"
        assert body["fallback_used"] is True
        assert body["fallback_reason"] == "PROVIDER_THROTTLED"
        assert body["usage"]["total_tokens"] == 70
        assert body["usage"]["estimated_cost_usd"] > 0.0
        assert body["latency_ms"] >= 0.0

        metrics = client.get("/metrics").json()
        assert metrics["total_requests"] == 1
        assert metrics["fallback_count"] == 1
        assert metrics["total_tokens_consumed"] == 70
        assert metrics["total_cost_usd"] == body["usage"]["estimated_cost_usd"]

        # /providers/toggle integrates cleanly with BedrockProviderAdapter
        tog = client.post(
            "/providers/toggle",
            json={"model_id": "balanced-std", "fault_mode": "unavailable"},
        )
        assert tog.status_code == 200
        assert app.state.container.provider.get_fault_mode("balanced-std") == "unavailable"
