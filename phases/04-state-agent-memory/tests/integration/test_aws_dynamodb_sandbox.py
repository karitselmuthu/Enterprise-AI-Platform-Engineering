"""Opt-in AWS Sandbox integration test for Phase 04 DynamoDBStateBackend."""

from __future__ import annotations

import os
import time
from uuid import uuid4

import pytest
from config.settings import load_state_settings
from handlers.storage_backend import DynamoDBStateBackend


@pytest.mark.integration
@pytest.mark.aws_sandbox
@pytest.mark.skipif(
    os.getenv("RUN_AWS_SANDBOX_TESTS") != "1",
    reason="Set RUN_AWS_SANDBOX_TESTS=1 with valid AWS credentials and STATE_TABLE_NAME to run.",
)
def test_aws_dynamodb_sandbox_roundtrip() -> None:
    cfg = load_state_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "AWS_DEFAULT_REGION": os.getenv("AWS_DEFAULT_REGION", "ap-south-1"),
            "STATE_BACKEND": "dynamodb",
            "STATE_TABLE_NAME": os.environ["STATE_TABLE_NAME"],
        }
    )
    backend = DynamoDBStateBackend(cfg)
    tenant_id = f"sandbox-{uuid4().hex[:8]}"
    state_key = "state-roundtrip"
    session_id = "sess-roundtrip"

    try:
        saved = backend.put_state(
            tenant_id=tenant_id,
            state_key=state_key,
            data={"stage": "sandbox"},
            expected_version=0,
            expires_epoch=time.time() + 300,
        )
        assert saved["version"] == 1

        loaded = backend.get_state(tenant_id, state_key)
        assert loaded is not None
        assert loaded["data"] == {"stage": "sandbox"}

        mem = backend.put_memory(
            tenant_id=tenant_id,
            session_id=session_id,
            memory_key="pref-1",
            memory_type="preference",
            content={"region": "us-east-1", "token": "sensitive-value"},
            expires_epoch=time.time() + 300,
        )
        assert mem["content"]["token"] == "[REDACTED]"

        listed = backend.list_memory(tenant_id, session_id)
        assert len(listed) == 1
    finally:
        backend.delete_state(tenant_id, state_key)
        backend.delete_memory_session(tenant_id, session_id)
