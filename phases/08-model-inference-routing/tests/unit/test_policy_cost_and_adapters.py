"""Unit tests for Phase 08 settings, policy routing, cost math, and SSM adapter."""

from unittest.mock import MagicMock

import pytest
from application.inference_service import calculate_cost_usd
from config.settings import InferenceConfigError, InferenceSettings, load_inference_settings
from handlers.ssm_policy_adapter import fetch_routing_primary_override
from providers.base import ProviderInvokeInput
from providers.bedrock_adapter import BedrockProviderAdapter


def test_load_inference_settings_and_policy_routes() -> None:
    cfg = load_inference_settings(env_overrides={})
    assert isinstance(cfg, InferenceSettings)
    assert cfg.phase_name == "08-model-inference-routing"
    assert cfg.port == 8008
    assert cfg.routes["classification"].primary == "fast-lite"
    assert cfg.routes["reasoning"].fallback_chain == ("balanced-std", "fast-lite")

    with pytest.raises(InferenceConfigError):
        load_inference_settings(env_overrides={"INF_PORT": "99999"})


def test_cost_calculation_and_ssm_override_adapter() -> None:
    cfg = load_inference_settings(env_overrides={})
    spec = cfg.models["balanced-std"]
    cost = calculate_cost_usd(spec, prompt_tokens=1000, completion_tokens=1000)
    assert cost == 0.006

    mock_ssm = MagicMock()
    mock_ssm.get_parameter.return_value = {"Parameter": {"Value": "fast-lite"}}
    model_id = fetch_routing_primary_override(cfg, "rag-qa", client=mock_ssm)
    assert model_id == "fast-lite"
    mock_ssm.get_parameter.assert_called_once_with(Name="/eaipe/phase08/routes/rag-qa/primary")


def test_bedrock_adapter_normalizes_mock_converse_response() -> None:
    cfg = load_inference_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "INF_BEDROCK_BALANCED_STD_ID": "apac.amazon.nova-micro-v1:0",
        }
    )
    mock_br = MagicMock()
    mock_br.converse.return_value = {
        "output": {"message": {"content": [{"text": "Grounded answer [doc@v1]"}]}},
        "usage": {"inputTokens": 42, "outputTokens": 12},
    }
    adapter = BedrockProviderAdapter(cfg, client=mock_br)
    assert adapter.is_model_available("balanced-std") is True
    res = adapter.invoke(
        "balanced-std",
        ProviderInvokeInput("Hello", 128, (), 250.0),
        cfg.models["balanced-std"],
    )
    assert res.output_text == "Grounded answer [doc@v1]"
    assert res.prompt_tokens == 42
    assert res.completion_tokens == 12
    assert mock_br.converse.call_args.kwargs["modelId"] == "apac.amazon.nova-micro-v1:0"
