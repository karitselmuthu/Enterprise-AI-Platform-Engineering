"""Deterministic contract tests for Phase 04 DynamoDBStateBackend and backend selection."""

from __future__ import annotations

import time
from typing import Any
from unittest.mock import patch

import pytest
from application.main import create_state_app
from botocore.exceptions import ClientError
from config.settings import load_state_settings
from fastapi.testclient import TestClient
from handlers.storage_backend import (
    DynamoDBStateBackend,
    SQLiteStateBackend,
    StorageError,
    StorageUnavailableError,
    VersionConflictError,
)


class _FakeDynamoDBClient:
    """In-memory DynamoDB single-table simulator supporting ConditionExpression and pagination."""

    def __init__(self, page_size: int = 2) -> None:
        self.items: dict[tuple[str, str], dict[str, Any]] = {}
        self.put_calls: list[dict[str, Any]] = []
        self.page_size = page_size
        self.fail_next_error: ClientError | None = None

    def _maybe_fail(self) -> None:
        if self.fail_next_error is not None:
            err = self.fail_next_error
            self.fail_next_error = None
            raise err

    def put_item(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        self.put_calls.append(kwargs)
        item = kwargs["Item"]
        key = (item["PK"]["S"], item["SK"]["S"])
        existing = self.items.get(key)
        cond = kwargs.get("ConditionExpression")
        expr_vals = kwargs.get("ExpressionAttributeValues", {})

        if cond == "attribute_not_exists(version)":
            if existing is not None and "version" in existing:
                raise ClientError(
                    {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}},
                    "PutItem",
                )
        elif cond == "attribute_not_exists(version) OR expires_epoch <= :now":
            if existing is not None and "version" in existing:
                now_val = float(expr_vals[":now"]["N"])
                exp = float(existing.get("expires_epoch", {}).get("N", "9999999999"))
                if exp > now_val:
                    raise ClientError(
                        {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Live"}},
                        "PutItem",
                    )
        elif cond == "version = :exp":
            exp_ver = expr_vals[":exp"]["N"]
            if existing is None or existing.get("version", {}).get("N") != exp_ver:
                raise ClientError(
                    {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Mismatch"}},
                    "PutItem",
                )

        self.items[key] = item
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_item(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        key = (kwargs["Key"]["PK"]["S"], kwargs["Key"]["SK"]["S"])
        item = self.items.get(key)
        return {"Item": dict(item)} if item is not None else {}

    def delete_item(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        key = (kwargs["Key"]["PK"]["S"], kwargs["Key"]["SK"]["S"])
        old = self.items.pop(key, None)
        if kwargs.get("ReturnValues") == "ALL_OLD" and old is not None:
            return {"Attributes": old}
        return {}

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        pk = kwargs["ExpressionAttributeValues"][":pk"]["S"]
        matched = sorted(
            [dict(v) for (item_pk, _), v in self.items.items() if item_pk == pk],
            key=lambda x: x["SK"]["S"],
        )
        start = int(kwargs.get("ExclusiveStartKey", {}).get("_idx", 0))
        page = matched[start : start + self.page_size]
        out: dict[str, Any] = {"Items": page}
        if start + self.page_size < len(matched):
            out["LastEvaluatedKey"] = {"_idx": start + self.page_size}
        return out

    def scan(self, **kwargs: Any) -> dict[str, Any]:
        self._maybe_fail()
        all_items = [dict(v) for v in self.items.values()]
        start = int(kwargs.get("ExclusiveStartKey", {}).get("_idx", 0))
        page = all_items[start : start + self.page_size]
        out: dict[str, Any] = {"Items": page}
        if start + self.page_size < len(all_items):
            out["LastEvaluatedKey"] = {"_idx": start + self.page_size}
        return out


@pytest.mark.unit
def test_dynamodb_backend_state_crud_optimistic_lock_and_ttl() -> None:
    cfg = load_state_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "STATE_BACKEND": "dynamodb",
            "STATE_TABLE_NAME": "test-state-table",
        }
    )
    fake = _FakeDynamoDBClient()
    backend = DynamoDBStateBackend(cfg, client=fake)

    assert backend.is_ready() is True
    assert backend.failover_active is False

    # Create-only (expected_version=0) -> ConditionExpression attribute_not_exists(version)
    rec1 = backend.put_state(
        "acme-fin", "exec-1", {"step": 1}, expected_version=0, expires_epoch=None
    )
    assert rec1["version"] == 1
    assert fake.put_calls[-1]["ConditionExpression"] == "attribute_not_exists(version)"
    assert fake.put_calls[-1]["Item"]["PK"]["S"] == "STATE#acme-fin"

    # CAS update (expected_version=1 -> version=2)
    rec2 = backend.put_state(
        "acme-fin", "exec-1", {"step": 2}, expected_version=1, expires_epoch=None
    )
    assert rec2["version"] == 2
    assert fake.put_calls[-1]["ConditionExpression"] == "version = :exp"

    # Stale CAS -> VersionConflictError (409)
    with pytest.raises(VersionConflictError) as conflict:
        backend.put_state("acme-fin", "exec-1", {"step": 3}, expected_version=1, expires_epoch=None)
    assert conflict.value.status_code == 409

    # ConditionalCheckFailedException from DynamoDB itself -> VersionConflictError
    fake.fail_next_error = None
    with patch.object(
        fake,
        "put_item",
        side_effect=ClientError(
            {"Error": {"Code": "ConditionalCheckFailedException", "Message": "race"}},
            "PutItem",
        ),
    ):
        with pytest.raises(VersionConflictError):
            backend.put_state(
                "acme-fin", "exec-1", {"step": 99}, expected_version=2, expires_epoch=None
            )

    # Read & expired TTL handling
    fetched = backend.get_state("acme-fin", "exec-1")
    assert fetched is not None
    assert fetched["data"] == {"step": 2}

    past = time.time() - 5.0
    backend.put_state(
        "acme-fin", "exec-exp", {"old": True}, expected_version=None, expires_epoch=past
    )
    assert backend.get_state("acme-fin", "exec-exp") is None

    # Recreating expired key with expected_version=0 succeeds
    recreated = backend.put_state(
        "acme-fin", "exec-exp", {"fresh": True}, expected_version=0, expires_epoch=time.time() + 60
    )
    assert recreated["version"] == 1

    # Delete state
    assert backend.delete_state("acme-fin", "exec-1") == 1
    assert backend.delete_state("acme-fin", "exec-1") == 0


@pytest.mark.unit
def test_dynamodb_backend_memory_redaction_list_sweep_and_counts() -> None:
    cfg = load_state_settings(
        env_overrides={
            "PLATFORM_ENV": "aws",
            "STATE_BACKEND": "dynamodb",
            "STATE_MAX_RECORDS_PER_SESSION": "3",
        }
    )
    fake = _FakeDynamoDBClient(page_size=1)
    backend = DynamoDBStateBackend(cfg, client=fake)

    # Memory put with sensitive field redaction
    saved = backend.put_memory(
        tenant_id="acme-fin",
        session_id="sess-9",
        memory_key="auth-ctx",
        memory_type="preference",
        content={"region": "us-east-1", "api_key": "super-secret", "nested": {"token": "abc"}},
        expires_epoch=time.time() + 120,
    )
    assert saved["content"]["api_key"] == "[REDACTED]"
    assert saved["content"]["nested"]["token"] == "[REDACTED]"
    assert ("MEM#acme-fin#sess-9", "auth-ctx") in fake.items

    backend.put_memory(
        tenant_id="acme-fin",
        session_id="sess-9",
        memory_key="fact-1",
        memory_type="semantic",
        content={"fact": "gold tier"},
        expires_epoch=time.time() + 120,
    )
    backend.put_memory(
        tenant_id="acme-fin",
        session_id="sess-9",
        memory_key="expired-1",
        memory_type="episodic",
        content={"note": "stale"},
        expires_epoch=time.time() - 10,
    )

    # Session cap enforced against active entries (expired one shouldn't block, add 1 more active)
    backend.put_memory(
        tenant_id="acme-fin",
        session_id="sess-9",
        memory_key="fact-2",
        memory_type="semantic",
        content={"fact": "365d"},
        expires_epoch=time.time() + 120,
    )
    with pytest.raises(StorageError) as cap_err:
        backend.put_memory(
            tenant_id="acme-fin",
            session_id="sess-9",
            memory_key="fact-3",
            memory_type="semantic",
            content={"fact": "overflow"},
            expires_epoch=time.time() + 120,
        )
    assert cap_err.value.status_code == 429

    # Add an expired state and expired memory for sweep_expired & counts
    backend.put_state("acme-fin", "s-live", {"ok": 1}, expected_version=0, expires_epoch=None)
    backend.put_state(
        "acme-fin", "s-dead", {"ok": 0}, expected_version=0, expires_epoch=time.time() - 5
    )
    # Re-add expired memory directly so sweep sees it before list_memory cleans it
    backend.put_memory(
        tenant_id="acme-fin",
        session_id="sess-other",
        memory_key="m-dead",
        memory_type="episodic",
        content={"x": 1},
        expires_epoch=time.time() - 5,
    )

    s_cnt, m_cnt = backend.counts()
    assert s_cnt == 1
    assert m_cnt == 3

    s_rem, m_rem = backend.sweep_expired()
    assert s_rem == 1
    assert m_rem == 2

    # Filter list_memory by memory_type
    semantics = backend.list_memory("acme-fin", "sess-9", memory_type="semantic")
    assert [e["memory_key"] for e in semantics] == ["fact-1", "fact-2"]

    # Delete single key, then remaining session
    assert backend.delete_memory_session("acme-fin", "sess-9", memory_key="fact-1") == 1
    assert backend.delete_memory_session("acme-fin", "sess-9") == 2


@pytest.mark.unit
def test_dynamodb_backend_selection_in_main_and_error_mapping() -> None:
    default_cfg = load_state_settings(env_overrides={})
    default_app = create_state_app(default_cfg)
    assert isinstance(default_app.state.container.backend, SQLiteStateBackend)

    ddb_cfg = load_state_settings(
        env_overrides={"STATE_BACKEND": "dynamodb", "PLATFORM_ENV": "aws"}
    )
    with patch("handlers.storage_backend.boto3.client", return_value=_FakeDynamoDBClient()):
        ddb_app = create_state_app(ddb_cfg)
        assert isinstance(ddb_app.state.container.backend, DynamoDBStateBackend)

        with TestClient(ddb_app) as client:
            assert client.get("/ready").status_code == 200
            put_res = client.put(
                "/state/acme-fin/k1",
                headers={"X-Tenant-ID": "acme-fin"},
                json={"data": {"v": "hello"}, "expected_version": 0},
            )
            assert put_res.status_code == 200
            assert put_res.json()["version"] == 1

            mem_res = client.put(
                "/memory/acme-fin/s1",
                headers={"X-Tenant-ID": "acme-fin"},
                json={"memory_key": "m1", "content": {"secret": "hidden", "ok": "yes"}},
            )
            assert mem_res.status_code == 200
            assert mem_res.json()["content"]["secret"] == "[REDACTED]"

            metrics = client.get("/metrics").json()
            assert metrics["active_state_records"] == 1
            assert metrics["active_memory_entries"] == 1

    # ClientError maps cleanly to StorageUnavailableError (503)
    fake = _FakeDynamoDBClient()
    fake.fail_next_error = ClientError(
        {"Error": {"Code": "ProvisionedThroughputExceededException", "Message": "throttled"}},
        "GetItem",
    )
    backend = DynamoDBStateBackend(ddb_cfg, client=fake)
    with pytest.raises(StorageUnavailableError) as err:
        backend.get_state("acme-fin", "k1")
    assert err.value.status_code == 503
