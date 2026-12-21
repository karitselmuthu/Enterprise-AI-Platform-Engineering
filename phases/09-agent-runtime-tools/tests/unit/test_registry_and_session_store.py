"""Unit tests for Phase 09 config, ToolRegistry validation, and DynamoDB adapter."""

from unittest.mock import MagicMock

import pytest
from application.models import PlannedAction
from application.tool_registry import ToolExecutionError, ToolRegistry
from config.settings import AgentConfigError, AgentRuntimeSettings, load_agent_settings
from handlers.session_store import AgentRunState, AgentSessionStore


def test_load_agent_settings_defaults_and_bounds() -> None:
    cfg = load_agent_settings(env_overrides={})
    assert isinstance(cfg, AgentRuntimeSettings)
    assert cfg.phase_name == "09-agent-runtime-tools"
    assert cfg.port == 8009
    assert cfg.default_max_steps == 6

    with pytest.raises(AgentConfigError):
        load_agent_settings(env_overrides={"AGENT_PORT": "99999"})


def test_tool_registry_validates_schemas_and_risk_flags() -> None:
    registry = ToolRegistry()
    tools = {t.name: t for t in registry.list_tools()}
    assert tools["scale_service_replicas"].requires_approval is True
    assert tools["lookup_ticket"].requires_approval is False

    with pytest.raises(ToolExecutionError) as exc_unknown:
        registry.get_and_validate("nonexistent_tool", {})
    assert exc_unknown.value.error_code == "UNKNOWN_TOOL"

    with pytest.raises(ToolExecutionError) as exc_args:
        registry.get_and_validate("lookup_ticket", {"ticket_id": "invalid"})
    assert exc_args.value.error_code == "INVALID_TOOL_ARGS"


def test_session_store_mirrors_checkpoint_to_dynamodb() -> None:
    cfg = load_agent_settings(env_overrides={})
    mock_ddb = MagicMock()
    store = AgentSessionStore(cfg, ddb_client=mock_ddb)
    state = AgentRunState(
        run_id="agt-unit-1",
        tenant_id="acme-fin",
        goal="test",
        status="AWAITING_APPROVAL",
        max_steps=6,
        max_tool_calls=5,
        planned_steps=[PlannedAction(action_type="FINAL_ANSWER", answer_text="done")],
    )
    store.save(state)
    mock_ddb.put_item.assert_called_once()
