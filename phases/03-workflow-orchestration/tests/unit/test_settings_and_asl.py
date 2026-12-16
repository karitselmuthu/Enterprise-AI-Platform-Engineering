"""Unit tests for Phase 03 settings and ASL contract loading."""

from pathlib import Path

import pytest
from config.settings import WorkflowConfigError, load_workflow_settings
from handlers.stepfunctions_adapter import load_asl_definition, start_aws_execution


@pytest.mark.unit
def test_load_workflow_settings_defaults_and_overrides() -> None:
    cfg = load_workflow_settings(
        env_overrides={
            "WORKFLOW_PORT": "8093",
            "WORKFLOW_MAX_RETRIES": "3",
            "WORKFLOW_FAILOVER_ENABLED": "false",
        }
    )
    assert cfg.port == 8093
    assert cfg.max_retries == 3
    assert cfg.failover_enabled is False


@pytest.mark.unit
def test_asl_definition_valid_and_adapter_calls_boto3_client() -> None:
    asl = load_asl_definition()
    assert asl["StartAt"] == "ReceiveRequest"
    expected_states = {
        "ReceiveRequest",
        "ValidateRequest",
        "ProcessTask",
        "VerifyOutput",
        "CompleteWorkflow",
    }
    assert expected_states <= set(asl["States"])

    class _FakeSfn:
        def start_execution(self, **kwargs):
            return {"executionArn": f"arn:aws:states:us-east-1:0:exec:{kwargs.get('name', 'x')}"}

    cfg = load_workflow_settings(
        env_overrides={"WORKFLOW_STATE_MACHINE_ARN": "arn:aws:states:us-east-1:0:sm:wf"}
    )
    out = start_aws_execution(cfg, {"ok": True}, name="run-1", client=_FakeSfn())
    assert out["executionArn"].endswith(":run-1")


@pytest.mark.unit
def test_missing_yaml_raises_config_error(tmp_path: Path) -> None:
    with pytest.raises(WorkflowConfigError):
        load_workflow_settings(config_path=tmp_path / "missing.yaml")
