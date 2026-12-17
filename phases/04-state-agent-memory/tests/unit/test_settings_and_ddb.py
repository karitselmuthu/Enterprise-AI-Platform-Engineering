"""Unit tests for Phase 04 settings loading and DynamoDB adapter."""

from pathlib import Path

import pytest
from config.settings import StateConfigError, load_state_settings
from handlers.storage_backend import DynamoDBAdapter


@pytest.mark.unit
def test_load_state_settings_and_ddb_adapter(tmp_path: Path) -> None:
    cfg = load_state_settings(
        env_overrides={
            "STATE_PORT": "8094",
            "STATE_DB_PATH": str(tmp_path / "p.db"),
            "STATE_STANDBY_DB_PATH": str(tmp_path / "s.db"),
            "STATE_FAILOVER_ENABLED": "false",
        }
    )
    assert cfg.port == 8094
    assert cfg.failover_enabled is False

    captured = {}

    class _FakeDDB:
        def put_item(self, **kwargs):
            captured.update(kwargs)
            return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    adapter = DynamoDBAdapter(cfg, client=_FakeDDB())
    res = adapter.put_state_item(
        tenant_id="acme-fin",
        state_key="exec-1",
        data={"step": "validate"},
        version=1,
        expected_version=0,
        ttl_epoch=1900000000,
    )
    assert res["ResponseMetadata"]["HTTPStatusCode"] == 200
    assert captured["ConditionExpression"] == "attribute_not_exists(version)"
    assert captured["Item"]["PK"]["S"] == "STATE#acme-fin"


@pytest.mark.unit
def test_missing_yaml_raises_config_error(tmp_path: Path) -> None:
    with pytest.raises(StateConfigError):
        load_state_settings(config_path=tmp_path / "missing.yaml")
