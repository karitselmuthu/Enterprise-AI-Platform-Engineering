"""Durable SQLite WAL backend, standby replica failover, and DynamoDB adapter."""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any, Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import StateSettings


class StorageError(Exception):
    """Base error mapped cleanly to HTTP error responses."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


class VersionConflictError(StorageError):
    """Raised when optimistic concurrency expected_version does not match stored version."""

    def __init__(self, key: str, expected: int, actual: int) -> None:
        super().__init__(
            409,
            "VERSION_CONFLICT",
            f"State '{key}' version mismatch: expected {expected}, found {actual}",
        )


class StorageUnavailableError(StorageError):
    """Raised when both primary and failover-enabled standby storage are unavailable."""

    def __init__(self, message: str = "Storage backend is unavailable") -> None:
        super().__init__(503, "STORAGE_UNAVAILABLE", message)


class RecordNotFoundError(StorageError):
    """Raised when requested state or memory entry is missing or expired."""

    def __init__(self, message: str) -> None:
        super().__init__(404, "RECORD_NOT_FOUND", message)


class StateBackend(Protocol):
    """Common storage contract satisfied by SQLiteStateBackend and DynamoDBStateBackend."""

    def close(self) -> None: ...

    def is_ready(self) -> bool: ...

    @property
    def failover_active(self) -> bool: ...

    def put_state(
        self,
        tenant_id: str,
        state_key: str,
        data: dict[str, Any],
        expected_version: int | None,
        expires_epoch: float | None,
    ) -> dict[str, Any]: ...

    def get_state(self, tenant_id: str, state_key: str) -> dict[str, Any] | None: ...

    def delete_state(self, tenant_id: str, state_key: str) -> int: ...

    def put_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_key: str,
        memory_type: str,
        content: dict[str, Any],
        expires_epoch: float | None,
    ) -> dict[str, Any]: ...

    def list_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_type: str | None = None,
    ) -> list[dict[str, Any]]: ...

    def delete_memory_session(
        self, tenant_id: str, session_id: str, memory_key: str | None = None
    ) -> int: ...

    def sweep_expired(self) -> tuple[int, int]: ...

    def counts(self) -> tuple[int, int]: ...


def redact_sensitive_fields(data: Any, redact_keys: tuple[str, ...]) -> Any:
    """Recursively mask sensitive keys before storage in agent memory or logs."""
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


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS state_records (
            tenant_id TEXT NOT NULL,
            state_key TEXT NOT NULL,
            data_json TEXT NOT NULL,
            version INTEGER NOT NULL,
            expires_epoch REAL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (tenant_id, state_key)
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS memory_entries (
            tenant_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            memory_key TEXT NOT NULL,
            memory_type TEXT NOT NULL,
            content_json TEXT NOT NULL,
            expires_epoch REAL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (tenant_id, session_id, memory_key)
        );
        """
    )
    conn.commit()


def _connect(db_path: str) -> sqlite3.Connection:
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _init_schema(conn)
    return conn


class SQLiteStateBackend:
    """Durable SQLite WAL storage engine with standby mirror and fault injection hooks."""

    def __init__(self, settings: StateSettings) -> None:
        self._lock = Lock()
        self._settings = settings
        self._primary_conn = _connect(settings.db_path)
        self._standby_conn = _connect(settings.standby_db_path)
        self._primary_available = True
        self._standby_available = True
        self._fail_next_write = False
        self._stale_read_mode = False
        self._failover_active = False

    def close(self) -> None:
        with self._lock:
            self._primary_conn.close()
            self._standby_conn.close()

    def set_primary_available(self, available: bool) -> None:
        with self._lock:
            self._primary_available = available

    def set_standby_available(self, available: bool) -> None:
        with self._lock:
            self._standby_available = available

    def set_fail_next_write(self, fail: bool = True) -> None:
        with self._lock:
            self._fail_next_write = fail

    def set_stale_read_mode(self, stale: bool) -> None:
        with self._lock:
            self._stale_read_mode = stale

    def is_ready(self) -> bool:
        with self._lock:
            if self._primary_available:
                return True
            return bool(self._settings.failover_enabled and self._standby_available)

    @property
    def failover_active(self) -> bool:
        with self._lock:
            return self._failover_active

    def _active_connections_locked(self) -> tuple[sqlite3.Connection, sqlite3.Connection | None]:
        if self._primary_available:
            self._failover_active = False
            mirror = self._standby_conn if self._standby_available else None
            return self._primary_conn, mirror
        if self._settings.failover_enabled and self._standby_available:
            self._failover_active = True
            return self._standby_conn, None
        raise StorageUnavailableError("Primary and standby storage backends are unavailable")

    def put_state(
        self,
        tenant_id: str,
        state_key: str,
        data: dict[str, Any],
        expected_version: int | None,
        expires_epoch: float | None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._fail_next_write:
                self._fail_next_write = False
                raise StorageUnavailableError("Injected write failure before commit")

            primary, mirror = self._active_connections_locked()
            now_epoch = datetime.now(UTC).timestamp()
            row = primary.execute(
                "SELECT version, expires_epoch FROM state_records "
                "WHERE tenant_id = ? AND state_key = ?",
                (tenant_id, state_key),
            ).fetchone()

            current_version = 0
            if row is not None:
                exp = row["expires_epoch"]
                if exp is not None and exp <= now_epoch:
                    primary.execute(
                        "DELETE FROM state_records WHERE tenant_id = ? AND state_key = ?",
                        (tenant_id, state_key),
                    )
                else:
                    current_version = int(row["version"])

            if expected_version is not None and expected_version != current_version:
                raise VersionConflictError(state_key, expected_version, current_version)

            next_version = current_version + 1
            updated_at = datetime.now(UTC).isoformat()
            data_json = json.dumps(data)

            for conn in [c for c in (primary, mirror) if c is not None]:
                conn.execute(
                    """
                    INSERT INTO state_records
                        (tenant_id, state_key, data_json, version, expires_epoch, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id, state_key) DO UPDATE SET
                        data_json = excluded.data_json,
                        version = excluded.version,
                        expires_epoch = excluded.expires_epoch,
                        updated_at = excluded.updated_at
                    """,
                    (tenant_id, state_key, data_json, next_version, expires_epoch, updated_at),
                )
                conn.commit()

            return {
                "tenant_id": tenant_id,
                "state_key": state_key,
                "data": data,
                "version": next_version,
                "expires_epoch": expires_epoch,
                "updated_at": updated_at,
            }

    def get_state(self, tenant_id: str, state_key: str) -> dict[str, Any] | None:
        with self._lock:
            primary, _ = self._active_connections_locked()
            conn = (
                self._standby_conn
                if self._stale_read_mode and self._standby_available
                else primary
            )
            row = conn.execute(
                "SELECT * FROM state_records WHERE tenant_id = ? AND state_key = ?",
                (tenant_id, state_key),
            ).fetchone()
            if row is None:
                return None

            now_epoch = datetime.now(UTC).timestamp()
            exp = row["expires_epoch"]
            if exp is not None and exp <= now_epoch:
                conn.execute(
                    "DELETE FROM state_records WHERE tenant_id = ? AND state_key = ?",
                    (tenant_id, state_key),
                )
                conn.commit()
                return None

            return {
                "tenant_id": row["tenant_id"],
                "state_key": row["state_key"],
                "data": json.loads(row["data_json"]),
                "version": int(row["version"]),
                "expires_epoch": exp,
                "updated_at": row["updated_at"],
            }

    def delete_state(self, tenant_id: str, state_key: str) -> int:
        with self._lock:
            primary, mirror = self._active_connections_locked()
            cur = primary.execute(
                "DELETE FROM state_records WHERE tenant_id = ? AND state_key = ?",
                (tenant_id, state_key),
            )
            primary.commit()
            if mirror is not None:
                mirror.execute(
                    "DELETE FROM state_records WHERE tenant_id = ? AND state_key = ?",
                    (tenant_id, state_key),
                )
                mirror.commit()
            return int(cur.rowcount)

    def put_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_key: str,
        memory_type: str,
        content: dict[str, Any],
        expires_epoch: float | None,
    ) -> dict[str, Any]:
        with self._lock:
            if self._fail_next_write:
                self._fail_next_write = False
                raise StorageUnavailableError("Injected memory write failure")
            primary, mirror = self._active_connections_locked()

            now_epoch = datetime.now(UTC).timestamp()
            existing = primary.execute(
                "SELECT 1 FROM memory_entries "
                "WHERE tenant_id = ? AND session_id = ? AND memory_key = ?",
                (tenant_id, session_id, memory_key),
            ).fetchone()
            if existing is None:
                count_row = primary.execute(
                    "SELECT COUNT(*) AS cnt FROM memory_entries "
                    "WHERE tenant_id = ? AND session_id = ? "
                    "AND (expires_epoch IS NULL OR expires_epoch > ?)",
                    (tenant_id, session_id, now_epoch),
                ).fetchone()
                if int(count_row["cnt"]) >= self._settings.max_records_per_session:
                    raise StorageError(
                        429,
                        "SESSION_MEMORY_LIMIT",
                        f"Session '{session_id}' reached max_records_per_session",
                    )

            updated_at = datetime.now(UTC).isoformat()
            content_json = json.dumps(content)
            for conn in [c for c in (primary, mirror) if c is not None]:
                conn.execute(
                    """
                    INSERT INTO memory_entries
                        (tenant_id, session_id, memory_key, memory_type, content_json,
                         expires_epoch, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id, session_id, memory_key) DO UPDATE SET
                        memory_type = excluded.memory_type,
                        content_json = excluded.content_json,
                        expires_epoch = excluded.expires_epoch,
                        updated_at = excluded.updated_at
                    """,
                    (
                        tenant_id,
                        session_id,
                        memory_key,
                        memory_type,
                        content_json,
                        expires_epoch,
                        updated_at,
                    ),
                )
                conn.commit()

            return {
                "tenant_id": tenant_id,
                "session_id": session_id,
                "memory_key": memory_key,
                "memory_type": memory_type,
                "content": content,
                "expires_epoch": expires_epoch,
                "updated_at": updated_at,
            }

    def list_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_type: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            primary, _ = self._active_connections_locked()
            now_epoch = datetime.now(UTC).timestamp()
            primary.execute(
                "DELETE FROM memory_entries WHERE expires_epoch IS NOT NULL AND expires_epoch <= ?",
                (now_epoch,),
            )
            primary.commit()

            if memory_type:
                rows = primary.execute(
                    "SELECT * FROM memory_entries "
                    "WHERE tenant_id = ? AND session_id = ? AND memory_type = ? "
                    "ORDER BY memory_key",
                    (tenant_id, session_id, memory_type),
                ).fetchall()
            else:
                rows = primary.execute(
                    "SELECT * FROM memory_entries "
                    "WHERE tenant_id = ? AND session_id = ? ORDER BY memory_key",
                    (tenant_id, session_id),
                ).fetchall()

            return [
                {
                    "tenant_id": r["tenant_id"],
                    "session_id": r["session_id"],
                    "memory_key": r["memory_key"],
                    "memory_type": r["memory_type"],
                    "content": json.loads(r["content_json"]),
                    "expires_epoch": r["expires_epoch"],
                    "updated_at": r["updated_at"],
                }
                for r in rows
            ]

    def delete_memory_session(
        self, tenant_id: str, session_id: str, memory_key: str | None = None
    ) -> int:
        with self._lock:
            primary, mirror = self._active_connections_locked()
            if memory_key:
                sql = (
                    "DELETE FROM memory_entries "
                    "WHERE tenant_id = ? AND session_id = ? AND memory_key = ?"
                )
                params: tuple[Any, ...] = (tenant_id, session_id, memory_key)
            else:
                sql = "DELETE FROM memory_entries WHERE tenant_id = ? AND session_id = ?"
                params = (tenant_id, session_id)

            cur = primary.execute(sql, params)
            primary.commit()
            if mirror is not None:
                mirror.execute(sql, params)
                mirror.commit()
            return int(cur.rowcount)

    def sweep_expired(self) -> tuple[int, int]:
        with self._lock:
            primary, mirror = self._active_connections_locked()
            now_epoch = datetime.now(UTC).timestamp()
            st_cur = primary.execute(
                "DELETE FROM state_records WHERE expires_epoch IS NOT NULL AND expires_epoch <= ?",
                (now_epoch,),
            )
            mem_cur = primary.execute(
                "DELETE FROM memory_entries WHERE expires_epoch IS NOT NULL AND expires_epoch <= ?",
                (now_epoch,),
            )
            primary.commit()
            if mirror is not None:
                mirror.execute(
                    "DELETE FROM state_records "
                    "WHERE expires_epoch IS NOT NULL AND expires_epoch <= ?",
                    (now_epoch,),
                )
                mirror.execute(
                    "DELETE FROM memory_entries "
                    "WHERE expires_epoch IS NOT NULL AND expires_epoch <= ?",
                    (now_epoch,),
                )
                mirror.commit()
            return int(st_cur.rowcount), int(mem_cur.rowcount)

    def counts(self) -> tuple[int, int]:
        with self._lock:
            primary, _ = self._active_connections_locked()
            now_epoch = datetime.now(UTC).timestamp()
            s_cnt = primary.execute(
                "SELECT COUNT(*) AS c FROM state_records "
                "WHERE expires_epoch IS NULL OR expires_epoch > ?",
                (now_epoch,),
            ).fetchone()["c"]
            m_cnt = primary.execute(
                "SELECT COUNT(*) AS c FROM memory_entries "
                "WHERE expires_epoch IS NULL OR expires_epoch > ?",
                (now_epoch,),
            ).fetchone()["c"]
            return int(s_cnt), int(m_cnt)


class DynamoDBAdapter:
    """Thin boto3 DynamoDB adapter aligned with Terraform single-table schema."""

    def __init__(self, settings: StateSettings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client

    def _ddb(self) -> Any:
        if self._client is not None:
            return self._client
        kwargs: dict[str, Any] = {"region_name": self._settings.aws_region}
        if self._settings.environment in {"local", "localstack"}:
            kwargs["endpoint_url"] = self._settings.localstack_endpoint
        self._client = boto3.client("dynamodb", **kwargs)
        return self._client

    def put_state_item(
        self,
        tenant_id: str,
        state_key: str,
        data: dict[str, Any],
        version: int,
        expected_version: int | None = None,
        ttl_epoch: int | None = None,
    ) -> dict[str, Any]:
        item: dict[str, Any] = {
            "PK": {"S": f"STATE#{tenant_id}"},
            "SK": {"S": state_key},
            "data": {"S": json.dumps(data)},
            "version": {"N": str(version)},
        }
        if ttl_epoch is not None:
            item["ttl_epoch"] = {"N": str(ttl_epoch)}
        params: dict[str, Any] = {"TableName": self._settings.table_name, "Item": item}
        if expected_version is not None:
            if expected_version == 0:
                params["ConditionExpression"] = "attribute_not_exists(version)"
            else:
                params["ConditionExpression"] = "version = :exp"
                params["ExpressionAttributeValues"] = {":exp": {"N": str(expected_version)}}
        res: dict[str, Any] = self._ddb().put_item(**params)
        return res


class DynamoDBStateBackend(DynamoDBAdapter):
    """Full StateBackend implementation backed by DynamoDB single-table PK/SK schema."""

    def __init__(self, settings: StateSettings, client: Any | None = None) -> None:
        super().__init__(settings, client=client)
        self._lock = Lock()
        self._available = True

    def close(self) -> None:
        return None

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def set_primary_available(self, available: bool) -> None:
        self.set_available(available)

    def is_ready(self) -> bool:
        with self._lock:
            return self._available

    @property
    def failover_active(self) -> bool:
        return False

    def _ensure_available(self) -> Any:
        with self._lock:
            if not self._available:
                raise StorageUnavailableError("DynamoDB storage backend is unavailable")
        return self._ddb()

    @staticmethod
    def _is_conditional_failure(exc: Exception) -> bool:
        if isinstance(exc, ClientError):
            code = exc.response.get("Error", {}).get("Code", "")
            return code == "ConditionalCheckFailedException"
        return type(exc).__name__ == "ConditionalCheckFailedException"

    @staticmethod
    def _parse_expiry(item: dict[str, Any]) -> float | None:
        if "expires_epoch" in item and "N" in item["expires_epoch"]:
            return float(item["expires_epoch"]["N"])
        if "ttl_epoch" in item and "N" in item["ttl_epoch"]:
            return float(item["ttl_epoch"]["N"])
        return None

    def _query_all(self, ddb: Any, pk: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {
            "TableName": self._settings.table_name,
            "KeyConditionExpression": "PK = :pk",
            "ExpressionAttributeValues": {":pk": {"S": pk}},
            "ConsistentRead": True,
        }
        while True:
            resp = ddb.query(**kwargs)
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return items

    def _scan_all(self, ddb: Any) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {"TableName": self._settings.table_name}
        while True:
            resp = ddb.scan(**kwargs)
            items.extend(resp.get("Items", []))
            last_key = resp.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return items

    def put_state(
        self,
        tenant_id: str,
        state_key: str,
        data: dict[str, Any],
        expected_version: int | None,
        expires_epoch: float | None,
    ) -> dict[str, Any]:
        ddb = self._ensure_available()
        pk = f"STATE#{tenant_id}"
        now_epoch = datetime.now(UTC).timestamp()

        try:
            existing_resp = ddb.get_item(
                TableName=self._settings.table_name,
                Key={"PK": {"S": pk}, "SK": {"S": state_key}},
                ConsistentRead=True,
            )
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB get_item failed: {exc}") from exc

        existing = existing_resp.get("Item")
        current_version = 0
        expired_existing = False
        if existing:
            exp = self._parse_expiry(existing)
            if exp is not None and exp <= now_epoch:
                expired_existing = True
            else:
                current_version = int(existing["version"]["N"])

        if expected_version is not None and expected_version != current_version:
            raise VersionConflictError(state_key, expected_version, current_version)

        next_version = current_version + 1
        updated_at = datetime.now(UTC).isoformat()
        item: dict[str, Any] = {
            "PK": {"S": pk},
            "SK": {"S": state_key},
            "tenant_id": {"S": tenant_id},
            "state_key": {"S": state_key},
            "data": {"S": json.dumps(data)},
            "version": {"N": str(next_version)},
            "updated_at": {"S": updated_at},
        }
        if expires_epoch is not None:
            item["expires_epoch"] = {"N": str(expires_epoch)}
            item["ttl_epoch"] = {"N": str(int(expires_epoch))}

        params: dict[str, Any] = {"TableName": self._settings.table_name, "Item": item}
        if expected_version is not None:
            if expected_version == 0:
                if expired_existing:
                    params["ConditionExpression"] = (
                        "attribute_not_exists(version) OR expires_epoch <= :now"
                    )
                    params["ExpressionAttributeValues"] = {":now": {"N": str(now_epoch)}}
                else:
                    params["ConditionExpression"] = "attribute_not_exists(version)"
            else:
                params["ConditionExpression"] = "version = :exp"
                params["ExpressionAttributeValues"] = {":exp": {"N": str(expected_version)}}

        try:
            ddb.put_item(**params)
        except Exception as exc:
            if self._is_conditional_failure(exc):
                raise VersionConflictError(
                    state_key, expected_version or 0, current_version
                ) from exc
            if isinstance(exc, (ClientError, BotoCoreError)):
                raise StorageUnavailableError(f"DynamoDB put_item failed: {exc}") from exc
            raise

        return {
            "tenant_id": tenant_id,
            "state_key": state_key,
            "data": data,
            "version": next_version,
            "expires_epoch": expires_epoch,
            "updated_at": updated_at,
        }

    def get_state(self, tenant_id: str, state_key: str) -> dict[str, Any] | None:
        ddb = self._ensure_available()
        pk = f"STATE#{tenant_id}"
        try:
            resp = ddb.get_item(
                TableName=self._settings.table_name,
                Key={"PK": {"S": pk}, "SK": {"S": state_key}},
                ConsistentRead=True,
            )
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB get_item failed: {exc}") from exc

        item = resp.get("Item")
        if not item:
            return None

        exp = self._parse_expiry(item)
        now_epoch = datetime.now(UTC).timestamp()
        if exp is not None and exp <= now_epoch:
            try:
                ddb.delete_item(
                    TableName=self._settings.table_name,
                    Key={"PK": {"S": pk}, "SK": {"S": state_key}},
                )
            except (ClientError, BotoCoreError):
                pass
            return None

        return {
            "tenant_id": item.get("tenant_id", {}).get("S", tenant_id),
            "state_key": item.get("state_key", {}).get("S", state_key),
            "data": json.loads(item["data"]["S"]),
            "version": int(item["version"]["N"]),
            "expires_epoch": exp,
            "updated_at": item.get("updated_at", {}).get("S") or datetime.now(UTC).isoformat(),
        }

    def delete_state(self, tenant_id: str, state_key: str) -> int:
        ddb = self._ensure_available()
        try:
            resp = ddb.delete_item(
                TableName=self._settings.table_name,
                Key={"PK": {"S": f"STATE#{tenant_id}"}, "SK": {"S": state_key}},
                ReturnValues="ALL_OLD",
            )
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB delete_item failed: {exc}") from exc
        return 1 if resp.get("Attributes") else 0

    def put_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_key: str,
        memory_type: str,
        content: dict[str, Any],
        expires_epoch: float | None,
    ) -> dict[str, Any]:
        ddb = self._ensure_available()
        pk = f"MEM#{tenant_id}#{session_id}"
        now_epoch = datetime.now(UTC).timestamp()

        try:
            existing = ddb.get_item(
                TableName=self._settings.table_name,
                Key={"PK": {"S": pk}, "SK": {"S": memory_key}},
                ConsistentRead=True,
            ).get("Item")
            if existing is None:
                session_items = self._query_all(ddb, pk)
                active_count = sum(
                    1
                    for entry in session_items
                    if (exp := self._parse_expiry(entry)) is None or exp > now_epoch
                )
                if active_count >= self._settings.max_records_per_session:
                    raise StorageError(
                        429,
                        "SESSION_MEMORY_LIMIT",
                        f"Session '{session_id}' reached max_records_per_session",
                    )

            sanitized = redact_sensitive_fields(content, self._settings.redact_keys)
            updated_at = datetime.now(UTC).isoformat()
            item: dict[str, Any] = {
                "PK": {"S": pk},
                "SK": {"S": memory_key},
                "tenant_id": {"S": tenant_id},
                "session_id": {"S": session_id},
                "memory_key": {"S": memory_key},
                "memory_type": {"S": memory_type},
                "content": {"S": json.dumps(sanitized)},
                "updated_at": {"S": updated_at},
            }
            if expires_epoch is not None:
                item["expires_epoch"] = {"N": str(expires_epoch)}
                item["ttl_epoch"] = {"N": str(int(expires_epoch))}
            ddb.put_item(TableName=self._settings.table_name, Item=item)
        except StorageError:
            raise
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB put_memory failed: {exc}") from exc

        return {
            "tenant_id": tenant_id,
            "session_id": session_id,
            "memory_key": memory_key,
            "memory_type": memory_type,
            "content": sanitized,
            "expires_epoch": expires_epoch,
            "updated_at": updated_at,
        }

    def list_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_type: str | None = None,
    ) -> list[dict[str, Any]]:
        ddb = self._ensure_available()
        pk = f"MEM#{tenant_id}#{session_id}"
        now_epoch = datetime.now(UTC).timestamp()

        try:
            items = self._query_all(ddb, pk)
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB query failed: {exc}") from exc

        entries: list[dict[str, Any]] = []
        for item in items:
            exp = self._parse_expiry(item)
            if exp is not None and exp <= now_epoch:
                try:
                    ddb.delete_item(
                        TableName=self._settings.table_name,
                        Key={"PK": item["PK"], "SK": item["SK"]},
                    )
                except (ClientError, BotoCoreError):
                    pass
                continue
            item_type = item.get("memory_type", {}).get("S", "episodic")
            if memory_type and item_type != memory_type:
                continue
            mkey = item.get("memory_key", {}).get("S", item["SK"]["S"])
            entries.append(
                {
                    "tenant_id": item.get("tenant_id", {}).get("S", tenant_id),
                    "session_id": item.get("session_id", {}).get("S", session_id),
                    "memory_key": mkey,
                    "memory_type": item_type,
                    "content": json.loads(item["content"]["S"]),
                    "expires_epoch": exp,
                    "updated_at": item.get("updated_at", {}).get("S")
                    or datetime.now(UTC).isoformat(),
                }
            )
        entries.sort(key=lambda r: r["memory_key"])
        return entries

    def delete_memory_session(
        self, tenant_id: str, session_id: str, memory_key: str | None = None
    ) -> int:
        ddb = self._ensure_available()
        pk = f"MEM#{tenant_id}#{session_id}"
        try:
            if memory_key:
                resp = ddb.delete_item(
                    TableName=self._settings.table_name,
                    Key={"PK": {"S": pk}, "SK": {"S": memory_key}},
                    ReturnValues="ALL_OLD",
                )
                return 1 if resp.get("Attributes") else 0

            items = self._query_all(ddb, pk)
            removed = 0
            for item in items:
                resp = ddb.delete_item(
                    TableName=self._settings.table_name,
                    Key={"PK": item["PK"], "SK": item["SK"]},
                    ReturnValues="ALL_OLD",
                )
                if resp.get("Attributes", item):
                    removed += 1
            return removed
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB delete_memory_session failed: {exc}") from exc

    def sweep_expired(self) -> tuple[int, int]:
        ddb = self._ensure_available()
        now_epoch = datetime.now(UTC).timestamp()
        try:
            items = self._scan_all(ddb)
            state_removed = 0
            mem_removed = 0
            for item in items:
                exp = self._parse_expiry(item)
                if exp is not None and exp <= now_epoch:
                    ddb.delete_item(
                        TableName=self._settings.table_name,
                        Key={"PK": item["PK"], "SK": item["SK"]},
                    )
                    pk_val = item["PK"]["S"]
                    if pk_val.startswith("STATE#"):
                        state_removed += 1
                    elif pk_val.startswith("MEM#"):
                        mem_removed += 1
            return state_removed, mem_removed
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB sweep_expired failed: {exc}") from exc

    def counts(self) -> tuple[int, int]:
        ddb = self._ensure_available()
        now_epoch = datetime.now(UTC).timestamp()
        try:
            items = self._scan_all(ddb)
        except (ClientError, BotoCoreError) as exc:
            raise StorageUnavailableError(f"DynamoDB counts failed: {exc}") from exc

        state_cnt = 0
        mem_cnt = 0
        for item in items:
            exp = self._parse_expiry(item)
            if exp is not None and exp <= now_epoch:
                continue
            pk_val = item["PK"]["S"]
            if pk_val.startswith("STATE#"):
                state_cnt += 1
            elif pk_val.startswith("MEM#"):
                mem_cnt += 1
        return state_cnt, mem_cnt
