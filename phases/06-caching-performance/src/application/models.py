"""Typed Pydantic contracts and Swagger examples for Phase 06 Caching & Performance."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SafeKeySegment = r"^[a-zA-Z0-9_.:-]+$"


class ReadWorkloadRequest(BaseModel):
    """Read request against the cache-aside workload endpoint."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "namespace": "policy",
                "resource_key": "sla-tier-gold",
                "use_cache": True,
                "ttl_seconds": 60.0,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    namespace: str = Field(default="policy", min_length=1, max_length=64, pattern=SafeKeySegment)
    resource_key: str = Field(..., min_length=1, max_length=128, pattern=SafeKeySegment)
    use_cache: bool = Field(default=True)
    ttl_seconds: float | None = Field(default=None, gt=0.0)


class OriginUpdateRequest(BaseModel):
    """Mutate origin data and optionally invalidate cache."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "namespace": "policy",
                "resource_key": "sla-tier-gold",
                "value": {"max_latency_ms": 150, "tier": "gold-v2"},
                "skip_invalidation": False,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    namespace: str = Field(default="policy", min_length=1, max_length=64, pattern=SafeKeySegment)
    resource_key: str = Field(..., min_length=1, max_length=128, pattern=SafeKeySegment)
    value: dict[str, Any] = Field(...)
    skip_invalidation: bool = Field(default=False)


class InvalidateCacheRequest(BaseModel):
    """Invalidate a specific key or an entire tenant prefix."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tenant_id": "acme-fin",
                "namespace": "policy",
                "resource_key": "sla-tier-gold",
                "all_for_tenant": False,
            }
        },
    )

    tenant_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    namespace: str = Field(default="policy", min_length=1, max_length=64, pattern=SafeKeySegment)
    resource_key: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=SafeKeySegment
    )
    all_for_tenant: bool = Field(default=False)


class ToggleCacheRequest(BaseModel):
    """Simulate cache outage or recovery for failure-injection testing."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"available": True}},
    )

    available: bool


class ReadWorkloadResponse(BaseModel):
    """Result of a workload read showing cache hit/fallback metadata and timing."""

    cache_key: str
    value: dict[str, Any]
    origin_version: int
    cache_hit: bool
    cache_fallback: bool
    latency_ms: float


class OriginUpdateResponse(BaseModel):
    """Result after updating the backing origin record."""

    cache_key: str
    origin_version: int
    cache_invalidated: bool
    updated_at: datetime


class InvalidateResponse(BaseModel):
    """Summary of evicted/invalidated cache entries."""

    removed_count: int
    scope: str


class CacheMetrics(BaseModel):
    """Live hit/miss, eviction, origin call, and fallback counters."""

    service: str = "06-caching-performance"
    cache_available: bool
    cache_enabled: bool
    entries: int
    max_entries: int
    hits: int
    misses: int
    hit_rate: float
    evictions: int
    expirations: int
    invalidations: int
    fallbacks: int
    origin_calls: int


class ProbeStatus(BaseModel):
    """Liveness and readiness probe payload."""

    service: str
    status: Literal["ok", "ready", "not_ready"]
    checks: dict[str, str] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
