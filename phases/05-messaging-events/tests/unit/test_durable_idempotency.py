"""Tests for durable cross-replica idempotency, leasing, retries, and retention TTL."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from application.main import create_messaging_app
from application.models import EventEnvelope
from botocore.exceptions import ClientError
from config.settings import MessagingConfigError, load_messaging_settings
from fastapi.testclient import TestClient
from handlers.idempotency import (
    DynamoDBIdempotencyStore,
    IdempotencyInProgressError,
    IdempotencyLedger,
    SQLiteIdempotencyStore,
)


@pytest.mark.unit
def test_consumer_restart_and_duplicate_after_success_persist_across_apps(tmp_path: Path) -> None:
    db_path = tmp_path / "restart-idempotency.db"
    cfg = load_messaging_settings(env_overrides={"MSG_IDEMPOTENCY_DB_PATH": str(db_path)})

    executions: list[str] = []

    def _side_effect(env: EventEnvelope) -> dict[str, Any]:
        executions.append(env.message_id)
        return {"applied_msg": env.message_id}

    app1 = create_messaging_app(settings=cfg, side_effect_callback=_side_effect)
    c1 = TestClient(app1)
    assert (
        c1.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "workflow.task.dispatched",
                "idempotency_key": "restart-key-1",
                "payload": {"step": 1},
            },
        ).status_code
        == 202
    )
    r1 = c1.post("/messages/consume", json={"max_messages": 10}).json()
    assert r1["outcomes"][0]["outcome"] == "PROCESSED"
    assert len(executions) == 1

    # Simulate full consumer process restart with a brand new FastAPI app sharing only db_path
    app2 = create_messaging_app(settings=cfg, side_effect_callback=_side_effect)
    c2 = TestClient(app2)
    assert (
        c2.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "workflow.task.dispatched",
                "idempotency_key": "restart-key-1",
                "payload": {"step": 1},
            },
        ).status_code
        == 202
    )
    r2 = c2.post("/messages/consume", json={"max_messages": 10}).json()
    assert r2["outcomes"][0]["outcome"] == "DUPLICATE_SKIPPED"
    assert len(executions) == 1
    assert c2.get("/metrics").json()["business_outcomes_applied"] == 1
    assert c2.get("/metrics").json()["duplicates_prevented"] == 1


@pytest.mark.unit
def test_two_concurrent_consumers_execute_side_effect_only_once(tmp_path: Path) -> None:
    db_path = tmp_path / "concurrent-idempotency.db"
    store_a = SQLiteIdempotencyStore(db_path, lease_seconds=10.0, retention_seconds=60)
    store_b = SQLiteIdempotencyStore(db_path, lease_seconds=10.0, retention_seconds=60)

    count_lock = threading.Lock()
    side_effect_calls = 0
    in_flight_entered = threading.Event()
    release_winner = threading.Event()

    def _slow_side_effect(env: EventEnvelope) -> dict[str, Any]:
        nonlocal side_effect_calls
        in_flight_entered.set()
        assert release_winner.wait(timeout=5.0)
        with count_lock:
            side_effect_calls += 1
        return {"ok": env.idempotency_key}

    ledger_a = IdempotencyLedger(side_effect_callback=_slow_side_effect, store=store_a)
    ledger_b = IdempotencyLedger(side_effect_callback=_slow_side_effect, store=store_b)

    env_a = EventEnvelope(
        idempotency_key="race-key-99",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={"run": 1},
    )
    env_b = EventEnvelope(
        idempotency_key="race-key-99",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={"run": 1},
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(ledger_a.execute_idempotent, env_a, worker_used="replica-a")
        assert in_flight_entered.wait(timeout=5.0)

        # While replica-a is actively IN_PROGRESS, replica-b must NOT execute side effect
        with pytest.raises(IdempotencyInProgressError):
            ledger_b.execute_idempotent(env_b, worker_used="replica-b")

        release_winner.set()
        outcome_a, dup_a = fut_a.result(timeout=5.0)
        assert dup_a is False
        assert outcome_a.result == {"ok": "race-key-99"}

    # Once replica-a completes, replica-b retry observes SUCCEEDED and skips side effect
    outcome_b, dup_b = ledger_b.execute_idempotent(env_b, worker_used="replica-b")
    assert dup_b is True
    assert outcome_b.result == {"ok": "race-key-99"}
    assert side_effect_calls == 1
    assert ledger_b.duplicates_prevented() == 1


@pytest.mark.unit
def test_retry_after_transient_side_effect_failure_succeeds_once(tmp_path: Path) -> None:
    db_path = tmp_path / "retry-idempotency.db"
    cfg = load_messaging_settings(
        env_overrides={
            "MSG_IDEMPOTENCY_DB_PATH": str(db_path),
            "MSG_VISIBILITY_TIMEOUT_SECONDS": "0.05",
            "MSG_MAX_RECEIVE_COUNT": "3",
        }
    )

    attempts = 0

    def _flaky_side_effect(env: EventEnvelope) -> dict[str, Any]:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("downstream timeout on first attempt")
        return {"attempt": attempts, "key": env.idempotency_key}

    app = create_messaging_app(settings=cfg, side_effect_callback=_flaky_side_effect)
    client = TestClient(app)

    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "state.checkpoint.saved",
                "idempotency_key": "retry-key-42",
                "payload": {"v": 2},
            },
        ).status_code
        == 202
    )

    # First delivery transitions IN_PROGRESS -> FAILED and requeues without applying side effect
    c1 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c1["outcomes"][0]["outcome"] == "RETRY_REQUEUED"
    assert c1["total_business_outcomes"] == 0

    # Second delivery reclaims FAILED -> IN_PROGRESS -> SUCCEEDED cleanly
    c2 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c2["outcomes"][0]["outcome"] == "PROCESSED"
    assert c2["total_business_outcomes"] == 1
    assert attempts == 2

    # Subsequent duplicate delivery skips without re-running side effect
    client.post(
        "/messages/publish",
        json={
            "tenant_id": "acme-fin",
            "event_type": "state.checkpoint.saved",
            "idempotency_key": "retry-key-42",
            "payload": {"v": 2},
        },
    )
    c3 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c3["outcomes"][0]["outcome"] == "DUPLICATE_SKIPPED"
    assert attempts == 2


@pytest.mark.unit
def test_ttl_only_purges_completed_records_and_never_duplicates_active_ops(tmp_path: Path) -> None:
    store = SQLiteIdempotencyStore(
        tmp_path / "ttl-idempotency.db",
        lease_seconds=100.0,
        retention_seconds=10,
    )
    t0 = 1_700_000_000.0

    # Active IN_PROGRESS operation claims key with no retention_ttl_at
    c1 = store.try_claim(
        "t1", "active-key", message_id="m1", worker_used="w1", now_epoch=t0
    )
    assert c1.decision == "CLAIMED" and c1.claim_token is not None

    # Even well past retention window (t0 + 50), purge_expired does NOT drop active lease
    assert store.purge_expired(now_epoch=t0 + 50.0) == 0
    c2 = store.try_claim(
        "t1", "active-key", message_id="m2", worker_used="w2", now_epoch=t0 + 50.0
    )
    assert c2.decision == "IN_PROGRESS"

    # Expired IN_PROGRESS lease (after t0 + 100s) can be reclaimed safely
    c3 = store.try_claim(
        "t1", "active-key", message_id="m3", worker_used="w3", now_epoch=t0 + 101.0
    )
    assert c3.decision == "CLAIMED" and c3.claim_token is not None

    # Completed record receives retention_ttl_at and is purged only after retention elapses
    from datetime import UTC, datetime

    from handlers.idempotency import BusinessOutcome

    store.mark_succeeded(
        "t1",
        "active-key",
        claim_token=c3.claim_token,
        outcome=BusinessOutcome(
            tenant_id="t1",
            idempotency_key="active-key",
            message_id="m3",
            worker_used="w3",
            applied_at=datetime.now(UTC),
            result={"done": True},
        ),
        now_epoch=t0 + 102.0,
    )
    assert store.purge_expired(now_epoch=t0 + 105.0) == 0
    assert store.purge_expired(now_epoch=t0 + 115.0) == 1
    assert store.outcome_count() == 0


@pytest.mark.unit
def test_dynamodb_idempotency_store_conditional_claims_and_ttl_semantics() -> None:
    cfg = load_messaging_settings(
        env_overrides={
            "MSG_IDEMPOTENCY_BACKEND": "dynamodb",
            "MSG_IDEMPOTENCY_TABLE_NAME": "eaipe-phase05-idempotency-test",
            "MSG_IDEMPOTENCY_LEASE_SECONDS": "20",
            "MSG_IDEMPOTENCY_RETENTION_SECONDS": "3600",
        }
    )

    class _ConditionalDynamoMock:
        def __init__(self) -> None:
            self.items: dict[str, dict[str, Any]] = {}

        def put_item(self, **kwargs):
            item = kwargs["Item"]
            pk = item["pk"]["S"]
            now_val = float(kwargs["ExpressionAttributeValues"][":now"]["N"])
            existing = self.items.get(pk)
            if existing is not None:
                st = existing["status"]["S"]
                lease_exp = float(existing.get("lease_expires_at", {}).get("N", "0"))
                if not (st == "FAILED" or (st == "IN_PROGRESS" and lease_exp <= now_val)):
                    raise ClientError(
                        {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}},
                        "PutItem",
                    )
            self.items[pk] = dict(item)
            return {}

        def update_item(self, **kwargs):
            pk = kwargs["Key"]["pk"]["S"]
            expr = kwargs["UpdateExpression"]
            if "ADD duplicates_prevented" in expr:
                cur = int(self.items.get(pk, {}).get("duplicates_prevented", {}).get("N", "0"))
                self.items[pk] = {"pk": {"S": pk}, "duplicates_prevented": {"N": str(cur + 1)}}
                return {}
            existing = self.items[pk]
            vals = kwargs["ExpressionAttributeValues"]
            if (
                existing["status"]["S"] != "IN_PROGRESS"
                or existing["claim_token"]["S"] != vals[":tok"]["S"]
            ):
                raise ClientError(
                    {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Fence"}},
                    "UpdateItem",
                )
            if vals.get(":succ"):
                existing["status"] = {"S": "SUCCEEDED"}
                existing["message_id"] = vals[":mid"]
                existing["worker_used"] = vals[":wrk"]
                existing["applied_at"] = vals[":ts"]
                existing["result_json"] = vals[":res"]
                existing["ttl_epoch"] = vals[":ttl"]
                existing.pop("lease_expires_at", None)
            elif vals.get(":fail"):
                existing["status"] = {"S": "FAILED"}
                existing["last_error"] = vals[":err"]
                existing["ttl_epoch"] = vals[":ttl"]
                existing.pop("lease_expires_at", None)
            return {}

        def get_item(self, **kwargs):
            pk = kwargs["Key"]["pk"]["S"]
            item = self.items.get(pk)
            return {"Item": dict(item)} if item else {}

        def scan(self, **kwargs):
            return {
                "Items": [
                    dict(v)
                    for v in self.items.values()
                    if v.get("status", {}).get("S") == "SUCCEEDED"
                ]
            }

    mock_ddb = _ConditionalDynamoMock()
    store = DynamoDBIdempotencyStore(cfg, client=mock_ddb)
    ledger = IdempotencyLedger(
        side_effect_callback=lambda env: {"ok": env.idempotency_key}, store=store
    )

    e = EventEnvelope(
        idempotency_key="ddb-k1",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={},
    )
    now = time.time()
    c1 = store.try_claim("acme-fin", "ddb-k1", message_id="m1", worker_used="w1", now_epoch=now)
    assert c1.decision == "CLAIMED"
    # Active IN_PROGRESS item must NOT have ttl_epoch
    assert "ttl_epoch" not in mock_ddb.items["acme-fin#ddb-k1"]

    # Concurrent consumer sees IN_PROGRESS
    c2 = store.try_claim("acme-fin", "ddb-k1", message_id="m2", worker_used="w2", now_epoch=now + 1)
    assert c2.decision == "IN_PROGRESS"

    # Transient failure -> FAILED -> reclaimable -> SUCCEEDED -> DUPLICATE
    store.mark_failed(
        "acme-fin",
        "ddb-k1",
        claim_token=c1.claim_token or "",
        error_detail="boom",
        now_epoch=now + 2,
    )
    assert mock_ddb.items["acme-fin#ddb-k1"]["status"]["S"] == "FAILED"
    assert "ttl_epoch" in mock_ddb.items["acme-fin#ddb-k1"]

    out1, dup1 = ledger.execute_idempotent(e, worker_used="w2")
    assert dup1 is False
    assert out1.result == {"ok": "ddb-k1"}
    assert "ttl_epoch" in mock_ddb.items["acme-fin#ddb-k1"]

    out2, dup2 = ledger.execute_idempotent(e, worker_used="w2")
    assert dup2 is True
    assert store.duplicates_prevented() == 1

    with pytest.raises(MessagingConfigError):
        load_messaging_settings(env_overrides={"MSG_IDEMPOTENCY_BACKEND": "redis"})
