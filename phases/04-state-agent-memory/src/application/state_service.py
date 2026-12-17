"""Short-term durable state CRUD with tenant isolation and optimistic concurrency."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from config.settings import StateSettings
from handlers.storage_backend import (
    RecordNotFoundError,
    SQLiteStateBackend,
    StorageError,
)
from platform_shared.logging import get_logger

from application.models import DeleteResponse, StatePutRequest, StateRecord


def enforce_tenant_isolation(path_tenant_id: str, header_tenant_id: str | None) -> None:
    """Reject requests whose explicit X-Tenant-ID header mismatches the resource tenant."""
    if header_tenant_id is not None and header_tenant_id != path_tenant_id:
        raise StorageError(
            403,
            "TENANT_ISOLATION_VIOLATION",
            f"Header X-Tenant-ID '{header_tenant_id}' cannot access tenant '{path_tenant_id}'",
        )


def _compute_expires_epoch(ttl_seconds: int | None, settings: StateSettings) -> float | None:
    if ttl_seconds is None:
        return None
    if ttl_seconds > settings.max_ttl_seconds:
        raise StorageError(
            422,
            "TTL_LIMIT_EXCEEDED",
            f"ttl_seconds ({ttl_seconds}) exceeds max_ttl_seconds ({settings.max_ttl_seconds})",
        )
    return (datetime.now(UTC) + timedelta(seconds=ttl_seconds)).timestamp()


class StateService:
    """Manages versioned workflow checkpoints and short-lived operational state."""

    def __init__(self, settings: StateSettings, backend: SQLiteStateBackend) -> None:
        self._settings = settings
        self._backend = backend
        self._logger = get_logger("04-state-agent-memory")

    def put_state(
        self,
        tenant_id: str,
        state_key: str,
        req: StatePutRequest,
        header_tenant_id: str | None = None,
    ) -> StateRecord:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        exp_epoch = _compute_expires_epoch(req.ttl_seconds, self._settings)
        saved = self._backend.put_state(
            tenant_id=tenant_id,
            state_key=state_key,
            data=req.data,
            expected_version=req.expected_version,
            expires_epoch=exp_epoch,
        )
        self._log_event(
            "state_saved",
            tenant_id=tenant_id,
            state_key=state_key,
            version=saved["version"],
        )
        return self._to_record(saved)

    def get_state(
        self,
        tenant_id: str,
        state_key: str,
        header_tenant_id: str | None = None,
    ) -> StateRecord:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        row = self._backend.get_state(tenant_id, state_key)
        if row is None:
            raise RecordNotFoundError(
                f"State '{tenant_id}/{state_key}' does not exist or has expired"
            )
        return self._to_record(row)

    def delete_state(
        self,
        tenant_id: str,
        state_key: str,
        header_tenant_id: str | None = None,
    ) -> DeleteResponse:
        enforce_tenant_isolation(tenant_id, header_tenant_id)
        removed = self._backend.delete_state(tenant_id, state_key)
        self._log_event(
            "state_deleted",
            tenant_id=tenant_id,
            state_key=state_key,
            deleted_count=removed,
        )
        return DeleteResponse(
            deleted=removed > 0,
            deleted_count=removed,
            scope=f"state:{tenant_id}/{state_key}",
        )

    @staticmethod
    def _to_record(row: dict[str, Any]) -> StateRecord:
        exp = row["expires_epoch"]
        return StateRecord(
            tenant_id=row["tenant_id"],
            state_key=row["state_key"],
            data=row["data"],
            version=row["version"],
            expires_at=datetime.fromtimestamp(exp, tz=UTC) if exp is not None else None,
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def _log_event(self, event: str, **fields: Any) -> None:
        self._logger.info(json.dumps({"event": event, **fields}, default=str))
