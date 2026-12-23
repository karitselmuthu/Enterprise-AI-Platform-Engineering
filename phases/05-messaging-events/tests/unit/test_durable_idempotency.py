"""Tests for durable cross-replica idempotency, leasing, retries, and retention TTL."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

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
    IdempotencyStoreUnavailableError,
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
            self.scan_calls: int = 0
            self.query_calls: int = 0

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
                meta = self.items.setdefault(pk, {"pk": {"S": pk}})
                cur = int(meta.get("duplicates_prevented", {}).get("N", "0"))
                meta["duplicates_prevented"] = {"N": str(cur + 1)}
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

        def query(self, **kwargs):
            self.query_calls += 1
            assert kwargs["IndexName"] == "status-index"
            assert "ConsistentRead" not in kwargs
            now_val = int(kwargs["ExpressionAttributeValues"][":now"]["N"])
            active = [
                dict(v)
                for v in self.items.values()
                if v.get("status", {}).get("S") == "SUCCEEDED"
                and ("ttl_epoch" not in v or int(v["ttl_epoch"]["N"]) > now_val)
            ]
            if len(active) > 1 and "ExclusiveStartKey" not in kwargs:
                return {"Count": 1, "LastEvaluatedKey": {"pk": active[0]["pk"]}}
            if "ExclusiveStartKey" in kwargs:
                return {"Count": len(active) - 1}
            return {"Count": len(active)}

        def scan(self, **kwargs):
            self.scan_calls += 1
            succeeded = [
                dict(v)
                for v in self.items.values()
                if v.get("status", {}).get("S") == "SUCCEEDED"
            ]
            # Exercise LastEvaluatedKey pagination when exclusive start key is absent
            if len(succeeded) > 1 and "ExclusiveStartKey" not in kwargs:
                return {"Items": succeeded[:1], "LastEvaluatedKey": {"pk": succeeded[0]["pk"]}}
            if "ExclusiveStartKey" in kwargs:
                return {"Items": succeeded[1:]}
            return {"Items": succeeded}

    mock_ddb = _ConditionalDynamoMock()
    # Pre-seed an existing non-expired item and an already-expired item before instantiating store
    mock_ddb.items["pre-existing#k0"] = {
        "pk": {"S": "pre-existing#k0"},
        "tenant_id": {"S": "pre-existing"},
        "idempotency_key": {"S": "k0"},
        "status": {"S": "SUCCEEDED"},
        "message_id": {"S": "m0"},
        "worker_used": {"S": "w0"},
        "applied_at": {"S": "2026-12-01T00:00:00+00:00"},
        "result_json": {"S": "{}"},
        "ttl_epoch": {"N": str(int(time.time()) + 3600)},
    }
    mock_ddb.items["expired#k-old"] = {
        "pk": {"S": "expired#k-old"},
        "tenant_id": {"S": "expired"},
        "idempotency_key": {"S": "k-old"},
        "status": {"S": "SUCCEEDED"},
        "message_id": {"S": "m-old"},
        "worker_used": {"S": "w0"},
        "applied_at": {"S": "2026-12-01T00:00:00+00:00"},
        "result_json": {"S": "{}"},
        "ttl_epoch": {"N": str(int(time.time()) - 10)},
    }
    store = DynamoDBIdempotencyStore(cfg, client=mock_ddb)
    # Pre-existing active record counted immediately; expired record excluded
    assert store.outcome_count() == 1
    assert mock_ddb.scan_calls == 0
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
    # outcome_count() reads GSI query without full-table scan (pre-existing + ddb-k1 = 2)
    assert store.outcome_count() == 2
    assert mock_ddb.scan_calls == 0

    # Verify paginated outcomes() and GSI expiry reflection
    e2 = EventEnvelope(
        idempotency_key="ddb-k2",
        tenant_id="acme-fin",
        event_type="service.requested",
        payload={},
    )
    _, dup_e2 = ledger.execute_idempotent(e2, worker_used="w2")
    assert dup_e2 is False
    assert store.outcome_count() == 3
    # When pre-existing record expires past ttl_epoch, count drops automatically
    mock_ddb.items["pre-existing#k0"]["ttl_epoch"] = {"N": str(int(time.time()) - 1)}
    assert store.outcome_count() == 2
    assert mock_ddb.scan_calls == 0
    assert len(store.outcomes()) == 4
    assert mock_ddb.scan_calls == 2

    # Both local and localstack environments route DynamoDB to localstack_endpoint; aws omits it
    for env_name, expect_ep in [("local", True), ("localstack", True), ("aws", False)]:
        mock_boto = MagicMock()
        c = load_messaging_settings(
            env_overrides={
                "PLATFORM_ENV": env_name,
                "MSG_BACKEND": "sqs",
                "LOCALSTACK_ENDPOINT": "http://localhost:4566",
            }
        )
        with patch("handlers.idempotency.boto3.client", return_value=mock_boto) as ctor:
            DynamoDBIdempotencyStore(c)
        call_kwargs = ctor.call_args.kwargs
        if expect_ep:
            assert call_kwargs["endpoint_url"] == "http://localhost:4566"
        else:
            assert "endpoint_url" not in call_kwargs

    with pytest.raises(MessagingConfigError):
        load_messaging_settings(env_overrides={"MSG_IDEMPOTENCY_BACKEND": "redis"})


@pytest.mark.unit
def test_default_sqlite_path_shares_state_across_restarts_without_env_override(
    tmp_path: Path,
) -> None:
    import tempfile

    q_name = f"shared-default-{tmp_path.name}"
    cfg = load_messaging_settings(env_overrides={"MSG_QUEUE_NAME": q_name})
    expected_db = Path(tempfile.gettempdir()) / "eaipe-phase05" / f"local-{q_name}-idempotency.db"
    expected_db.unlink(missing_ok=True)
    calls = 0

    def _se(env: EventEnvelope) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return {"k": env.idempotency_key}

    try:
        c1 = TestClient(create_messaging_app(settings=cfg, side_effect_callback=_se))
        assert (
            c1.post(
                "/messages/publish",
                json={
                    "tenant_id": "acme-fin",
                    "event_type": "service.requested",
                    "idempotency_key": "shared-def-1",
                    "payload": {},
                },
            ).status_code
            == 202
        )
        assert c1.post("/messages/consume", json={"max_messages": 10}).json()["outcomes"][0][
            "outcome"
        ] == "PROCESSED"

        c2 = TestClient(create_messaging_app(settings=cfg, side_effect_callback=_se))
        assert (
            c2.post(
                "/messages/publish",
                json={
                    "tenant_id": "acme-fin",
                    "event_type": "service.requested",
                    "idempotency_key": "shared-def-1",
                    "payload": {},
                },
            ).status_code
            == 202
        )
        r2 = c2.post("/messages/consume", json={"max_messages": 10}).json()
        assert r2["outcomes"][0]["outcome"] == "DUPLICATE_SKIPPED"
        assert calls == 1
        assert expected_db.exists()
    finally:
        expected_db.unlink(missing_ok=True)


@pytest.mark.unit
def test_in_progress_lease_deferral_prevents_premature_dlq_eviction(tmp_path: Path) -> None:
    cfg = load_messaging_settings(
        env_overrides={
            "MSG_VISIBILITY_TIMEOUT_SECONDS": "0.5",
            "MSG_MAX_RECEIVE_COUNT": "3",
            "MSG_IDEMPOTENCY_LEASE_SECONDS": "0.25",
            "MSG_IDEMPOTENCY_DB_PATH": str(tmp_path / "dlq-lease.db"),
        }
    )
    app = create_messaging_app(settings=cfg)
    store = app.state.container.ledger.store
    client = TestClient(app)

    # Simulate another worker actively holding an IN_PROGRESS lease for 0.25s
    claim = store.try_claim("acme-fin", "slow-worker-key", message_id="m0", worker_used="w0")
    assert claim.decision == "CLAIMED"

    assert (
        client.post(
            "/messages/publish",
            json={
                "tenant_id": "acme-fin",
                "event_type": "workflow.task.dispatched",
                "idempotency_key": "slow-worker-key",
                "payload": {},
            },
        ).status_code
        == 202
    )

    # First delivery hits IN_PROGRESS -> deferred until lease ends (NOT in DLQ)
    c1 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c1["outcomes"][0]["outcome"] == "RETRY_REQUEUED"
    assert client.get("/metrics").json()["dlq_depth"] == 0

    # Immediate re-poll stays empty while deferred until lease expiry
    assert client.post("/messages/consume", json={"max_messages": 10}).json()["received"] == 0
    assert client.get("/metrics").json()["dlq_depth"] == 0

    # After lease expires (> 0.25s), consumer reclaims expired lease and processes cleanly
    time.sleep(0.30)
    c2 = client.post("/messages/consume", json={"max_messages": 10}).json()
    assert c2["outcomes"][0]["outcome"] == "PROCESSED"
    assert client.get("/metrics").json()["dlq_depth"] == 0


@pytest.mark.unit
def test_mark_succeeded_failure_retries_and_never_marks_failed(tmp_path: Path) -> None:
    inner = SQLiteIdempotencyStore(tmp_path / "persist-retry.db", lease_seconds=30.0)
    calls = 0

    class _FlakyPersistStore:
        def __init__(self, fail_times: int) -> None:
            self.fail_times = fail_times
            self.mark_failed_calls = 0

        def try_claim(self, *args: Any, **kwargs: Any):
            return inner.try_claim(*args, **kwargs)

        def mark_succeeded(self, *args: Any, **kwargs: Any) -> None:
            if self.fail_times > 0:
                self.fail_times -= 1
                raise IdempotencyStoreUnavailableError("transient write timeout")
            inner.mark_succeeded(*args, **kwargs)

        def mark_failed(self, *args: Any, **kwargs: Any) -> None:
            self.mark_failed_calls += 1
            inner.mark_failed(*args, **kwargs)

        def is_applied(self, t: str, k: str) -> bool:
            return inner.is_applied(t, k)

        def outcome_count(self) -> int:
            return inner.outcome_count()

        def duplicates_prevented(self) -> int:
            return inner.duplicates_prevented()

        def outcomes(self):
            return inner.outcomes()

        def purge_expired(self, now_epoch: float | None = None) -> int:
            return inner.purge_expired(now_epoch)

    def _side_effect(env: EventEnvelope) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return {"id": env.idempotency_key}

    flaky_once = _FlakyPersistStore(fail_times=1)
    ledger1 = IdempotencyLedger(side_effect_callback=_side_effect, store=flaky_once)
    out, dup = ledger1.execute_idempotent(
        EventEnvelope(
            idempotency_key="k-retry-write",
            tenant_id="t1",
            event_type="service.requested",
        ),
        worker_used="w1",
    )
    assert dup is False
    assert out.result == {"id": "k-retry-write"}
    assert calls == 1
    assert flaky_once.mark_failed_calls == 0

    # Persistent mark_succeeded failure (>3 retries) must NOT call mark_failed or re-run work
    always_fail = _FlakyPersistStore(fail_times=10)
    ledger2 = IdempotencyLedger(side_effect_callback=_side_effect, store=always_fail)
    with pytest.raises(IdempotencyStoreUnavailableError):
        ledger2.execute_idempotent(
            EventEnvelope(
                idempotency_key="k-hard-write-fail", tenant_id="t1", event_type="service.requested"
            ),
            worker_used="w1",
        )
    assert calls == 2
    assert always_fail.mark_failed_calls == 0
    reclaim = inner.try_claim("t1", "k-hard-write-fail", message_id="m2", worker_used="w2")
    assert reclaim.decision == "IN_PROGRESS"
