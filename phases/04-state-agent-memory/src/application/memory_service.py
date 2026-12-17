"""Contextual agent memory management with privacy redaction, retention, and erasure."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from config.settings import StateSettings
from handlers.storage_backend import (
    RecordNotFoundError,
    SQLiteStateBackend,
    StorageError,
    redact_sensitive_fields,
)
from platform_shared.logging import get_logger

from application.models import (
    DeleteResponse,
    MemoryEntry,
    MemoryPutRequest,
    MemoryType,
    RetentionSweepResult,
)
from application.state_service import enforce_tenant_isolation


class MemoryService:
    """Manages tenant/session memory entries with redaction and GDPR-style erasure."""

    def __init__(self, settings: StateSettings, backend: SQLiteStateBackend) -> None:
        self._settings = settings
        self._backend = backend
        self._logger = get_logger("04-state-agent-memory")

    def put_memory(
        self,
        tenant_id: str,
        session_id: str,
        req: MemoryPutRequest,
        header_tenant_id: str | None = None,
    ) -> MemoryEntry:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        ttl = req.ttl_seconds if req.ttl_seconds is not None else self._settings.default_ttl_seconds
        if ttl > self._settings.max_ttl_seconds:
            raise StorageError(
                422,
                "TTL_LIMIT_EXCEEDED",
                f"ttl_seconds ({ttl}) exceeds max_ttl_seconds ({self._settings.max_ttl_seconds})",
            )
        exp_epoch = (datetime.now(UTC) + timedelta(seconds=ttl)).timestamp()
        sanitized = redact_sensitive_fields(req.content, self._settings.redact_keys)

        saved = self._backend.put_memory(
            tenant_id=tenant_id,
            session_id=session_id,
            memory_key=req.memory_key,
            memory_type=req.memory_type,
            content=sanitized,
            expires_epoch=exp_epoch,
        )
        self._log_event(
            "memory_saved",
            tenant_id=tenant_id,
            session_id=session_id,
            memory_key=req.memory_key,
            memory_type=req.memory_type,
        )
        return self._to_entry(saved)

    def list_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_type: MemoryType | None = None,
        header_tenant_id: str | None = None,
    ) -> list[MemoryEntry]:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        rows = self._backend.list_memory(tenant_id, session_id, memory_type=memory_type)
        return [self._to_entry(row) for row in rows]

    def get_memory_entry(
        self,
        tenant_id: str,
        session_id: str,
        memory_key: str,
        header_tenant_id: str | None = None,
    ) -> MemoryEntry:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        for item in self.list_memory(tenant_id, session_id, header_tenant_id=header_tenant_id):
            if item.memory_key == memory_key:
                return item
        raise RecordNotFoundError(
            f"Memory '{tenant_id}/{session_id}/{memory_key}' not found or expired"
        )

    def erase_session_memory(
        self,
        tenant_id: str,
        session_id: str,
        memory_key: str | None = None,
        header_tenant_id: str | None = None,
    ) -> DeleteResponse:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        removed = self._backend.delete_memory_session(
            tenant_id, session_id, memory_key=memory_key
        )
        self._log_event(
            "memory_erased",
            tenant_id=tenant_id,
            session_id=session_id,
            memory_key=memory_key or "*",
            deleted_count=removed,
        )
        return DeleteResponse(
            deleted=removed > 0,
            deleted_count=removed,
            scope=f"memory:{tenant_id}/{session_id}",
        )

    def sweep_expired(self) -> RetentionSweepResult:
        state_removed, memory_removed = self._backend.sweep_expired()
        self._log_event(
            "retention_sweep_completed",
            expired_state_removed=state_removed,
            expired_memory_removed=memory_removed,
        )
        return RetentionSweepResult(
            expired_state_removed=state_removed,
            expired_memory_removed=memory_removed,
        )

    @staticmethod
    def _to_entry(row: dict[str, Any]) -> MemoryEntry:
        exp = row["expires_epoch"]
        return MemoryEntry(
            tenant_id=row["tenant_id"],
            session_id=row["session_id"],
            memory_key=row["memory_key"],
            memory_type=row["memory_type"],
            content=row["content"],
            expires_at=datetime.fromtimestamp(exp, tz=UTC) if exp is not None else None,
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def _log_event(self, event: str, **fields: Any) -> None:
        self._logger.info(json.dumps({"event": event, **fields}, default=str))
