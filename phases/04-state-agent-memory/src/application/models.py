"""Typed Pydantic contracts and Swagger examples for Phase 04 State & Agent Memory."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryType = Literal["episodic", "semantic", "preference"]
TenantPattern = r"^[a-zA-Z0-9_-]+$"


class StatePutRequest(BaseModel):
    """Create or update short-term durable execution/session state."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "data": {"status": "PAUSED", "next_step_index": 2, "completed_steps": ["receive"]},
                "expected_version": None,
                "ttl_seconds": 3600,
            }
        },
    )

    data: dict[str, Any] = Field(...)
    expected_version: int | None = Field(default=None, ge=0)
    ttl_seconds: int | None = Field(default=None, ge=1)


class StateRecord(BaseModel):
    """Persisted short-term state record with optimistic lock version."""

    tenant_id: str
    state_key: str
    data: dict[str, Any]
    version: int
    expires_at: datetime | None = None
    updated_at: datetime


class MemoryPutRequest(BaseModel):
    """Store or update contextual agent memory within a tenant session."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "memory_key": "user-pref-region",
                "memory_type": "preference",
                "content": {"preferred_region": "us-east-1", "output_format": "concise"},
                "ttl_seconds": 86400,
            }
        },
    )

    memory_key: str = Field(..., min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_.:-]+$")
    memory_type: MemoryType = "episodic"
    content: dict[str, Any] = Field(...)
    ttl_seconds: int | None = Field(default=None, ge=1)


class MemoryEntry(BaseModel):
    """Stored contextual memory entry after privacy redaction."""

    tenant_id: str
    session_id: str
    memory_key: str
    memory_type: MemoryType
    content: dict[str, Any]
    expires_at: datetime | None = None
    updated_at: datetime


class DeleteResponse(BaseModel):
    """Confirmation payload after explicit state deletion or session memory erasure."""

    deleted: bool
    deleted_count: int
    scope: str


class RetentionSweepResult(BaseModel):
    """Summary returned by POST /retention/sweep."""

    expired_state_removed: int
    expired_memory_removed: int
    swept_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ProbeStatus(BaseModel):
    """Liveness and readiness probe response."""

    service: str
    status: Literal["ok", "ready", "not_ready"]
    checks: dict[str, str] = Field(default_factory=dict)
    failover_active: bool = False
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class StorageMetrics(BaseModel):
    """Operational counts for state and memory partitions."""

    service: str = "04-state-agent-memory"
    active_state_records: int
    active_memory_entries: int
    failover_active: bool
