"""Durable cross-replica consumer idempotency stores and transactional ledger."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol
from uuid import uuid4

import boto3
from application.models import EventEnvelope
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import MessagingSettings

IdempotencyStatus = Literal["IN_PROGRESS", "SUCCEEDED", "FAILED"]


class IdempotencyInProgressError(RuntimeError):
    """Raised when another active consumer replica holds an unexpired execution lease."""

    def __init__(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        lease_expires_at: float | None = None,
    ) -> None:
        super().__init__(
            f"Idempotency key '{tenant_id}#{idempotency_key}' "
            "currently IN_PROGRESS on another consumer"
        )
        self.tenant_id = tenant_id
        self.idempotency_key = idempotency_key
        self.lease_expires_at = lease_expires_at

    def remaining_seconds(self, now_epoch: float | None = None) -> float:
        now = time.time() if now_epoch is None else float(now_epoch)
        if self.lease_expires_at is None:
            return 1.0
        return max(0.05, self.lease_expires_at - now)


class IdempotencyStoreUnavailableError(RuntimeError):
    """Raised when the backing durable idempotency store cannot complete a conditional write."""


@dataclass(frozen=True)
class BusinessOutcome:
    """Recorded business execution linked to a unique (tenant_id, idempotency_key)."""

    tenant_id: str
    idempotency_key: str
    message_id: str
    worker_used: str
    applied_at: datetime
    result: dict[str, Any]


@dataclass(frozen=True)
class ClaimResult:
    """Outcome of a conditional claim against durable cross-replica state."""

    decision: Literal["CLAIMED", "DUPLICATE", "IN_PROGRESS"]
    claim_token: str | None = None
    outcome: BusinessOutcome | None = None
    lease_expires_at: float | None = None


def _composite_key(tenant_id: str, idempotency_key: str) -> str:
    return f"{tenant_id}#{idempotency_key}"


def redact_sensitive_fields(data: Any, redact_keys: tuple[str, ...]) -> Any:
    """Recursively mask sensitive fields before emitting JSON logs."""
    if isinstance(data, dict):
        return {
            key: (
                "[REDACTED]"
                if str(key).lower() in redact_keys
                else redact_sensitive_fields(val, redact_keys)
            )
            for key, val in data.items()
        }
    if isinstance(data, list):
        return [redact_sensitive_fields(item, redact_keys) for item in data]
    return data


class IdempotencyStore(Protocol):
    """Conditional, cross-replica persistent idempotency contract."""

    def try_claim(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        message_id: str,
        worker_used: str,
        now_epoch: float | None = None,
    ) -> ClaimResult: ...

    def mark_succeeded(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        outcome: BusinessOutcome,
        now_epoch: float | None = None,
    ) -> None: ...

    def mark_failed(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        error_detail: str,
        now_epoch: float | None = None,
    ) -> None: ...

    def is_applied(self, tenant_id: str, idempotency_key: str) -> bool: ...

    def outcome_count(self) -> int: ...

    def duplicates_prevented(self) -> int: ...

    def outcomes(self) -> list[BusinessOutcome]: ...

    def purge_expired(self, now_epoch: float | None = None) -> int: ...


class SQLiteIdempotencyStore:
    """Cross-replica SQLite WAL store using BEGIN IMMEDIATE conditional claims."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        lease_seconds: float = 30.0,
        retention_seconds: int = 86400,
    ) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lease_seconds = float(lease_seconds)
        self._retention_seconds = int(retention_seconds)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self._db_path),
            timeout=10.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS idempotency_records (
                    pk TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    claim_token TEXT NOT NULL,
                    message_id TEXT NOT NULL,
                    worker_used TEXT NOT NULL,
                    lease_expires_at REAL,
                    retention_ttl_at INTEGER,
                    applied_at TEXT,
                    result_json TEXT,
                    last_error TEXT
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS idempotency_metrics (
                    metric_name TEXT PRIMARY KEY,
                    metric_value INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO idempotency_metrics (metric_name, metric_value)
                VALUES ('duplicates_prevented', 0);
                """
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()

    def try_claim(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        message_id: str,
        worker_used: str,
        now_epoch: float | None = None,
    ) -> ClaimResult:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        claim_token = uuid4().hex
        lease_exp = now + self._lease_seconds

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT * FROM idempotency_records WHERE pk = ?", (pk,)
            ).fetchone()

            if row is None:
                # Active IN_PROGRESS rows omit retention_ttl_at so expiry never duplicates work
                conn.execute(
                    """
                    INSERT INTO idempotency_records (
                        pk, tenant_id, idempotency_key, status, claim_token,
                        message_id, worker_used, lease_expires_at, retention_ttl_at
                    ) VALUES (?, ?, ?, 'IN_PROGRESS', ?, ?, ?, ?, NULL)
                    """,
                    (
                        pk,
                        tenant_id,
                        idempotency_key,
                        claim_token,
                        message_id,
                        worker_used,
                        lease_exp,
                    ),
                )
                conn.execute("COMMIT;")
                return ClaimResult(decision="CLAIMED", claim_token=claim_token)

            status = row["status"]
            if status == "SUCCEEDED":
                conn.execute(
                    """
                    UPDATE idempotency_metrics
                    SET metric_value = metric_value + 1
                    WHERE metric_name = 'duplicates_prevented'
                    """
                )
                conn.execute("COMMIT;")
                return ClaimResult(decision="DUPLICATE", outcome=self._row_to_outcome(row))

            row_lease_exp = float(row["lease_expires_at"] or 0.0)
            if status == "IN_PROGRESS" and now < row_lease_exp:
                conn.execute("ROLLBACK;")
                return ClaimResult(decision="IN_PROGRESS", lease_expires_at=row_lease_exp)

            # Reclaim FAILED or expired IN_PROGRESS lease with fresh token & clear retention TTL
            cur = conn.execute(
                """
                UPDATE idempotency_records
                SET status = 'IN_PROGRESS',
                    claim_token = ?,
                    message_id = ?,
                    worker_used = ?,
                    lease_expires_at = ?,
                    retention_ttl_at = NULL,
                    last_error = NULL
                WHERE pk = ?
                  AND (status = 'FAILED' OR (status = 'IN_PROGRESS' AND lease_expires_at <= ?))
                """,
                (claim_token, message_id, worker_used, lease_exp, pk, now),
            )
            if cur.rowcount == 1:
                conn.execute("COMMIT;")
                return ClaimResult(decision="CLAIMED", claim_token=claim_token)
            conn.execute("ROLLBACK;")
            return ClaimResult(decision="IN_PROGRESS")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def mark_succeeded(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        outcome: BusinessOutcome,
        now_epoch: float | None = None,
    ) -> None:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        retention_ttl = int(now + self._retention_seconds)
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            cur = conn.execute(
                """
                UPDATE idempotency_records
                SET status = 'SUCCEEDED',
                    message_id = ?,
                    worker_used = ?,
                    lease_expires_at = NULL,
                    retention_ttl_at = ?,
                    applied_at = ?,
                    result_json = ?,
                    last_error = NULL
                WHERE pk = ? AND status = 'IN_PROGRESS' AND claim_token = ?
                """,
                (
                    outcome.message_id,
                    outcome.worker_used,
                    retention_ttl,
                    outcome.applied_at.isoformat(),
                    json.dumps(outcome.result, sort_keys=True),
                    pk,
                    claim_token,
                ),
            )
            if cur.rowcount != 1:
                conn.execute("ROLLBACK;")
                raise IdempotencyStoreUnavailableError(
                    f"Fencing token mismatch completing idempotency key '{pk}'"
                )
            conn.execute("COMMIT;")
        finally:
            conn.close()

    def mark_failed(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        error_detail: str,
        now_epoch: float | None = None,
    ) -> None:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        retention_ttl = int(now + self._retention_seconds)
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                UPDATE idempotency_records
                SET status = 'FAILED',
                    lease_expires_at = NULL,
                    retention_ttl_at = ?,
                    last_error = ?
                WHERE pk = ? AND status = 'IN_PROGRESS' AND claim_token = ?
                """,
                (retention_ttl, error_detail[:500], pk, claim_token),
            )
            conn.execute("COMMIT;")
        finally:
            conn.close()

    def is_applied(self, tenant_id: str, idempotency_key: str) -> bool:
        pk = _composite_key(tenant_id, idempotency_key)
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT 1 FROM idempotency_records WHERE pk = ? AND status = 'SUCCEEDED'", (pk,)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    def outcome_count(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM idempotency_records WHERE status = 'SUCCEEDED'"
            ).fetchone()
            return int(row["cnt"]) if row else 0
        finally:
            conn.close()

    def duplicates_prevented(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT metric_value FROM idempotency_metrics "
                "WHERE metric_name = 'duplicates_prevented'"
            ).fetchone()
            return int(row["metric_value"]) if row else 0
        finally:
            conn.close()

    def outcomes(self) -> list[BusinessOutcome]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM idempotency_records WHERE status = 'SUCCEEDED' ORDER BY rowid ASC"
            ).fetchall()
            return [self._row_to_outcome(r) for r in rows]
        finally:
            conn.close()

    def purge_expired(self, now_epoch: float | None = None) -> int:
        """Delete completed records past retention TTL; keep active IN_PROGRESS leases."""
        now = int(time.time() if now_epoch is None else now_epoch)
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            cur = conn.execute(
                """
                DELETE FROM idempotency_records
                WHERE status IN ('SUCCEEDED', 'FAILED')
                  AND retention_ttl_at IS NOT NULL
                  AND retention_ttl_at <= ?
                """,
                (now,),
            )
            conn.execute("COMMIT;")
            return int(cur.rowcount)
        finally:
            conn.close()

    @staticmethod
    def _row_to_outcome(row: sqlite3.Row) -> BusinessOutcome:
        return BusinessOutcome(
            tenant_id=str(row["tenant_id"]),
            idempotency_key=str(row["idempotency_key"]),
            message_id=str(row["message_id"]),
            worker_used=str(row["worker_used"]),
            applied_at=datetime.fromisoformat(str(row["applied_at"])),
            result=json.loads(str(row["result_json"] or "{}")),
        )


class DynamoDBIdempotencyStore:
    """Cross-replica DynamoDB store with conditional claims and retention-only TTL."""

    _META_PK = "__META__#STATS"

    def __init__(
        self,
        settings: MessagingSettings,
        *,
        client: Any | None = None,
    ) -> None:
        self._table = settings.idempotency_table_name
        self._lease_seconds = float(settings.idempotency_lease_seconds)
        self._retention_seconds = int(settings.idempotency_retention_seconds)
        if client is not None:
            self._client = client
        else:
            kwargs: dict[str, Any] = {"region_name": settings.aws_region}
            if settings.environment in {"local", "localstack"}:
                kwargs["endpoint_url"] = settings.localstack_endpoint
            self._client = boto3.client("dynamodb", **kwargs)

    def try_claim(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        message_id: str,
        worker_used: str,
        now_epoch: float | None = None,
    ) -> ClaimResult:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        claim_token = uuid4().hex
        lease_exp = f"{now + self._lease_seconds:.6f}"

        try:
            # Omit ttl_epoch while IN_PROGRESS so DynamoDB TTL never expires active leases
            self._client.put_item(
                TableName=self._table,
                Item={
                    "pk": {"S": pk},
                    "tenant_id": {"S": tenant_id},
                    "idempotency_key": {"S": idempotency_key},
                    "status": {"S": "IN_PROGRESS"},
                    "claim_token": {"S": claim_token},
                    "message_id": {"S": message_id},
                    "worker_used": {"S": worker_used},
                    "lease_expires_at": {"N": lease_exp},
                },
                ConditionExpression=(
                    "attribute_not_exists(pk) OR #st = :failed "
                    "OR (#st = :in_prog AND lease_expires_at <= :now)"
                ),
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={
                    ":failed": {"S": "FAILED"},
                    ":in_prog": {"S": "IN_PROGRESS"},
                    ":now": {"N": f"{now:.6f}"},
                },
            )
            return ClaimResult(decision="CLAIMED", claim_token=claim_token)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code != "ConditionalCheckFailedException":
                raise IdempotencyStoreUnavailableError(f"DynamoDB claim failed: {exc}") from exc
        except BotoCoreError as exc:
            raise IdempotencyStoreUnavailableError(f"DynamoDB claim failed: {exc}") from exc

        existing = self._get_record(pk)
        if existing is None:
            return ClaimResult(decision="IN_PROGRESS")
        status = existing.get("status", {}).get("S")
        if status == "SUCCEEDED":
            self._increment_duplicates_counter()
            return ClaimResult(decision="DUPLICATE", outcome=self._item_to_outcome(existing))
        raw_lease = existing.get("lease_expires_at", {}).get("N")
        return ClaimResult(
            decision="IN_PROGRESS",
            lease_expires_at=float(raw_lease) if raw_lease is not None else None,
        )

    def mark_succeeded(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        outcome: BusinessOutcome,
        now_epoch: float | None = None,
    ) -> None:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        retention_ttl = int(now + self._retention_seconds)
        try:
            self._client.update_item(
                TableName=self._table,
                Key={"pk": {"S": pk}},
                ConditionExpression="#st = :in_prog AND claim_token = :tok",
                UpdateExpression=(
                    "SET #st = :succ, message_id = :mid, worker_used = :wrk, "
                    "applied_at = :ts, result_json = :res, ttl_epoch = :ttl "
                    "REMOVE lease_expires_at, last_error"
                ),
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={
                    ":in_prog": {"S": "IN_PROGRESS"},
                    ":tok": {"S": claim_token},
                    ":succ": {"S": "SUCCEEDED"},
                    ":mid": {"S": outcome.message_id},
                    ":wrk": {"S": outcome.worker_used},
                    ":ts": {"S": outcome.applied_at.isoformat()},
                    ":res": {"S": json.dumps(outcome.result, sort_keys=True)},
                    ":ttl": {"N": str(retention_ttl)},
                },
            )
        except (ClientError, BotoCoreError) as exc:
            raise IdempotencyStoreUnavailableError(
                f"DynamoDB mark_succeeded failed: {exc}"
            ) from exc

    def mark_failed(
        self,
        tenant_id: str,
        idempotency_key: str,
        *,
        claim_token: str,
        error_detail: str,
        now_epoch: float | None = None,
    ) -> None:
        now = time.time() if now_epoch is None else float(now_epoch)
        pk = _composite_key(tenant_id, idempotency_key)
        retention_ttl = int(now + self._retention_seconds)
        try:
            self._client.update_item(
                TableName=self._table,
                Key={"pk": {"S": pk}},
                ConditionExpression="#st = :in_prog AND claim_token = :tok",
                UpdateExpression=(
                    "SET #st = :fail, last_error = :err, ttl_epoch = :ttl REMOVE lease_expires_at"
                ),
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={
                    ":in_prog": {"S": "IN_PROGRESS"},
                    ":tok": {"S": claim_token},
                    ":fail": {"S": "FAILED"},
                    ":err": {"S": error_detail[:500]},
                    ":ttl": {"N": str(retention_ttl)},
                },
            )
        except (ClientError, BotoCoreError) as exc:
            raise IdempotencyStoreUnavailableError(f"DynamoDB mark_failed failed: {exc}") from exc

    def is_applied(self, tenant_id: str, idempotency_key: str) -> bool:
        item = self._get_record(_composite_key(tenant_id, idempotency_key))
        return bool(item and item.get("status", {}).get("S") == "SUCCEEDED")

    def outcome_count(self) -> int:
        """Count active SUCCEEDED records via status-index GSI without split-brain drift."""
        now_s = str(int(time.time()))
        query_kwargs: dict[str, Any] = {
            "TableName": self._table,
            "IndexName": "status-index",
            "KeyConditionExpression": "#st = :succ",
            "FilterExpression": "attribute_not_exists(ttl_epoch) OR ttl_epoch > :now",
            "ExpressionAttributeNames": {"#st": "status"},
            "ExpressionAttributeValues": {":succ": {"S": "SUCCEEDED"}, ":now": {"N": now_s}},
            "Select": "COUNT",
        }
        total = 0
        try:
            while True:
                resp = self._client.query(**query_kwargs)
                total += int(resp.get("Count", 0))
                last_key = resp.get("LastEvaluatedKey")
                if not last_key:
                    break
                query_kwargs["ExclusiveStartKey"] = last_key
            return total
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code not in {"ValidationException", "ResourceNotFoundException"}:
                raise IdempotencyStoreUnavailableError(
                    f"DynamoDB outcome_count query failed: {exc}"
                ) from exc
        except BotoCoreError as exc:
            raise IdempotencyStoreUnavailableError(
                f"DynamoDB outcome_count query failed: {exc}"
            ) from exc

        # Fallback for legacy tables without status-index GSI
        return self._scan_active_outcome_count(now_s)

    def _scan_active_outcome_count(self, now_s: str) -> int:
        scan_kwargs: dict[str, Any] = {
            "TableName": self._table,
            "FilterExpression": (
                "#st = :succ AND (attribute_not_exists(ttl_epoch) OR ttl_epoch > :now)"
            ),
            "ExpressionAttributeNames": {"#st": "status"},
            "ExpressionAttributeValues": {":succ": {"S": "SUCCEEDED"}, ":now": {"N": now_s}},
            "Select": "COUNT",
            "ConsistentRead": True,
        }
        total = 0
        while True:
            try:
                resp = self._client.scan(**scan_kwargs)
            except (ClientError, BotoCoreError) as exc:
                raise IdempotencyStoreUnavailableError(f"DynamoDB scan failed: {exc}") from exc
            total += int(resp.get("Count", len(resp.get("Items", []))))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key
        return total

    def duplicates_prevented(self) -> int:
        item = self._get_record(self._META_PK)
        if not item:
            return 0
        return int(item.get("duplicates_prevented", {}).get("N", "0"))

    def outcomes(self) -> list[BusinessOutcome]:
        items: list[dict[str, Any]] = []
        scan_kwargs: dict[str, Any] = {
            "TableName": self._table,
            "FilterExpression": "#st = :succ",
            "ExpressionAttributeNames": {"#st": "status"},
            "ExpressionAttributeValues": {":succ": {"S": "SUCCEEDED"}},
            "ConsistentRead": True,
        }
        while True:
            try:
                resp = self._client.scan(**scan_kwargs)
            except (ClientError, BotoCoreError) as exc:
                raise IdempotencyStoreUnavailableError(f"DynamoDB scan failed: {exc}") from exc
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            scan_kwargs["ExclusiveStartKey"] = last_key
        return [self._item_to_outcome(item) for item in items]

    def purge_expired(self, now_epoch: float | None = None) -> int:
        # Native DynamoDB TTL sweeps completed records carrying ttl_epoch asynchronously; active
        # IN_PROGRESS records intentionally lack ttl_epoch.
        del now_epoch
        return 0

    def _get_record(self, pk: str) -> dict[str, Any] | None:
        try:
            resp = self._client.get_item(
                TableName=self._table, Key={"pk": {"S": pk}}, ConsistentRead=True
            )
        except (ClientError, BotoCoreError) as exc:
            raise IdempotencyStoreUnavailableError(f"DynamoDB get_item failed: {exc}") from exc
        return resp.get("Item")

    def _increment_duplicates_counter(self) -> None:
        try:
            self._client.update_item(
                TableName=self._table,
                Key={"pk": {"S": self._META_PK}},
                UpdateExpression="ADD duplicates_prevented :one",
                ExpressionAttributeValues={":one": {"N": "1"}},
            )
        except (ClientError, BotoCoreError):
            pass

    @staticmethod
    def _item_to_outcome(item: dict[str, Any]) -> BusinessOutcome:
        return BusinessOutcome(
            tenant_id=item["tenant_id"]["S"],
            idempotency_key=item["idempotency_key"]["S"],
            message_id=item["message_id"]["S"],
            worker_used=item["worker_used"]["S"],
            applied_at=datetime.fromisoformat(item["applied_at"]["S"]),
            result=json.loads(item.get("result_json", {}).get("S", "{}")),
        )


def build_idempotency_store(settings: MessagingSettings) -> IdempotencyStore:
    """Instantiate durable SQLite or DynamoDB idempotency store from settings."""
    if settings.idempotency_backend == "dynamodb":
        return DynamoDBIdempotencyStore(settings)
    db_path = settings.idempotency_db_path.strip()
    if not db_path:
        shared_dir = Path(tempfile.gettempdir()) / "eaipe-phase05"
        shared_dir.mkdir(parents=True, exist_ok=True)
        db_path = str(shared_dir / f"{settings.environment}-{settings.queue_name}-idempotency.db")
    return SQLiteIdempotencyStore(
        db_path=db_path,
        lease_seconds=settings.idempotency_lease_seconds,
        retention_seconds=settings.idempotency_retention_seconds,
    )


class IdempotencyLedger:
    """Cross-replica idempotency coordinator delegating all state to a durable IdempotencyStore."""

    _PERSIST_RETRIES = 3

    def __init__(
        self,
        side_effect_callback: Callable[[EventEnvelope], dict[str, Any]] | None = None,
        *,
        store: IdempotencyStore | None = None,
        settings: MessagingSettings | None = None,
    ) -> None:
        if store is not None:
            self._store = store
        elif settings is not None:
            self._store = build_idempotency_store(settings)
        else:
            temp_dir = Path(tempfile.mkdtemp(prefix="eaipe-p05-idem-"))
            self._store = SQLiteIdempotencyStore(temp_dir / "idempotency.db")
        self._side_effect_callback = side_effect_callback

    @property
    def store(self) -> IdempotencyStore:
        return self._store

    def is_applied(self, tenant_id: str, idempotency_key: str) -> bool:
        return self._store.is_applied(tenant_id, idempotency_key)

    def _persist_succeeded_with_retry(
        self,
        envelope: EventEnvelope,
        *,
        claim_token: str,
        outcome: BusinessOutcome,
        now_epoch: float | None,
    ) -> None:
        last_exc: Exception | None = None
        for attempt in range(self._PERSIST_RETRIES):
            try:
                self._store.mark_succeeded(
                    envelope.tenant_id,
                    envelope.idempotency_key,
                    claim_token=claim_token,
                    outcome=outcome,
                    now_epoch=now_epoch,
                )
                return
            except (IdempotencyStoreUnavailableError, sqlite3.OperationalError) as exc:
                last_exc = exc
                if attempt + 1 < self._PERSIST_RETRIES:
                    time.sleep(0.01 * (attempt + 1))
        raise IdempotencyStoreUnavailableError(
            f"Failed to persist SUCCEEDED outcome after {self._PERSIST_RETRIES} retries: {last_exc}"
        ) from last_exc

    def execute_idempotent(
        self,
        envelope: EventEnvelope,
        *,
        worker_used: str,
        now_epoch: float | None = None,
    ) -> tuple[BusinessOutcome, bool]:
        """Claim conditionally across replicas, run side effect once, and finalize durable state."""
        claim = self._store.try_claim(
            envelope.tenant_id,
            envelope.idempotency_key,
            message_id=envelope.message_id,
            worker_used=worker_used,
            now_epoch=now_epoch,
        )
        if claim.decision == "DUPLICATE" and claim.outcome is not None:
            return claim.outcome, True
        if claim.decision == "IN_PROGRESS" or claim.claim_token is None:
            raise IdempotencyInProgressError(
                envelope.tenant_id,
                envelope.idempotency_key,
                lease_expires_at=claim.lease_expires_at,
            )

        # Only side-effect failures mark the record FAILED; persistence writes retry separately
        try:
            result = (
                self._side_effect_callback(envelope)
                if self._side_effect_callback is not None
                else {"event_type": envelope.event_type, "applied": True}
            )
        except Exception as exc:
            self._store.mark_failed(
                envelope.tenant_id,
                envelope.idempotency_key,
                claim_token=claim.claim_token,
                error_detail=str(exc),
                now_epoch=now_epoch,
            )
            raise

        outcome = BusinessOutcome(
            tenant_id=envelope.tenant_id,
            idempotency_key=envelope.idempotency_key,
            message_id=envelope.message_id,
            worker_used=worker_used,
            applied_at=datetime.now(UTC),
            result=result,
        )
        self._persist_succeeded_with_retry(
            envelope,
            claim_token=claim.claim_token,
            outcome=outcome,
            now_epoch=now_epoch,
        )
        return outcome, False

    def outcome_count(self) -> int:
        return self._store.outcome_count()

    def duplicates_prevented(self) -> int:
        return self._store.duplicates_prevented()

    def outcomes(self) -> list[BusinessOutcome]:
        return self._store.outcomes()
