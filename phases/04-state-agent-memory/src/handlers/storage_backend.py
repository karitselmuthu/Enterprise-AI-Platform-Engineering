"""Durable SQLite WAL backend, standby replica failover, and DynamoDB adapter."""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

import boto3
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
