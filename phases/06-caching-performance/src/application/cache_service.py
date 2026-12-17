"""Bounded LRU + TTL cache service with single-flight stampede protection and fallback."""

import json
import time
from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from typing import Any

from config.settings import CacheSettings
from platform_shared.logging import get_logger

from application.models import (
    CacheMetrics,
    InvalidateCacheRequest,
    InvalidateResponse,
    OriginUpdateRequest,
    OriginUpdateResponse,
    ReadWorkloadRequest,
    ReadWorkloadResponse,
)
from application.workload import DeterministicWorkload


class CacheServiceError(Exception):
    """Base error mapped cleanly to HTTP error responses."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass
class _CacheItem:
    value: dict[str, Any]
    origin_version: int
    expires_at: float


class CacheService:
    """Thread-safe LRU + TTL cache wrapping an expensive DeterministicWorkload."""

    def __init__(self, settings: CacheSettings, workload: DeterministicWorkload) -> None:
        self._settings = settings
        self._workload = workload
        self._logger = get_logger("06-caching-performance")
        self._cache_lock = Lock()
        self._key_locks_guard = Lock()
        self._key_locks: dict[str, Lock] = {}
        self._entries: OrderedDict[str, _CacheItem] = OrderedDict()

        self._available = True
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._expirations = 0
        self._invalidations = 0
        self._fallbacks = 0

    def set_available(self, available: bool) -> None:
        with self._cache_lock:
            self._available = available

    def is_available(self) -> bool:
        with self._cache_lock:
            return self._available

    def _get_key_lock(self, key: str) -> Lock:
        with self._key_locks_guard:
            if key not in self._key_locks:
                self._key_locks[key] = Lock()
            return self._key_locks[key]

    def read(self, req: ReadWorkloadRequest) -> ReadWorkloadResponse:
        """Read via cache-aside or bypass to origin on baseline/outage."""
        start = time.perf_counter()
        key = self._workload.build_key(req.tenant_id, req.namespace, req.resource_key)
        ttl = req.ttl_seconds if req.ttl_seconds is not None else self._settings.default_ttl_seconds
        if ttl > self._settings.max_ttl_seconds:
            raise CacheServiceError(
                422,
                "TTL_LIMIT_EXCEEDED",
                f"ttl_seconds ({ttl}) exceeds max_ttl_seconds ({self._settings.max_ttl_seconds})",
            )

        if not (self._settings.enabled and req.use_cache):
            val, ver = self._workload.read_origin(req.tenant_id, req.namespace, req.resource_key)
            elapsed = (time.perf_counter() - start) * 1000.0
            return ReadWorkloadResponse(
                cache_key=key,
                value=val,
                origin_version=ver,
                cache_hit=False,
                cache_fallback=False,
                latency_ms=round(elapsed, 3),
            )

        if not self.is_available():
            return self._handle_outage(req, key, start)

        hit_item = self._lookup(key)
        if hit_item is not None:
            elapsed = (time.perf_counter() - start) * 1000.0
            return ReadWorkloadResponse(
                cache_key=key,
                value=hit_item.value,
                origin_version=hit_item.origin_version,
                cache_hit=True,
                cache_fallback=False,
                latency_ms=round(elapsed, 3),
            )

        if self._settings.singleflight_enabled:
            key_lock = self._get_key_lock(key)
            with key_lock:
                if not self.is_available():
                    return self._handle_outage(req, key, start)
                second_check = self._lookup(key)
                if second_check is not None:
                    elapsed = (time.perf_counter() - start) * 1000.0
                    return ReadWorkloadResponse(
                        cache_key=key,
                        value=second_check.value,
                        origin_version=second_check.origin_version,
                        cache_hit=True,
                        cache_fallback=False,
                        latency_ms=round(elapsed, 3),
                    )
                val, ver = self._fetch_and_populate(req, key, ttl)
        else:
            val, ver = self._fetch_and_populate(req, key, ttl)

        elapsed = (time.perf_counter() - start) * 1000.0
        return ReadWorkloadResponse(
            cache_key=key,
            value=val,
            origin_version=ver,
            cache_hit=False,
            cache_fallback=False,
            latency_ms=round(elapsed, 3),
        )

    def _handle_outage(
        self, req: ReadWorkloadRequest, key: str, start: float
    ) -> ReadWorkloadResponse:
        if not self._settings.fail_open_on_cache_error:
            raise CacheServiceError(503, "CACHE_UNAVAILABLE", "Cache outage and fail-open disabled")
        with self._cache_lock:
            self._fallbacks += 1
        val, ver = self._workload.read_origin(req.tenant_id, req.namespace, req.resource_key)
        elapsed = (time.perf_counter() - start) * 1000.0
        return ReadWorkloadResponse(
            cache_key=key,
            value=val,
            origin_version=ver,
            cache_hit=False,
            cache_fallback=True,
            latency_ms=round(elapsed, 3),
        )

    def _lookup(self, key: str) -> _CacheItem | None:
        now = time.monotonic()
        with self._cache_lock:
            item = self._entries.get(key)
            if item is None:
                return None
            if item.expires_at <= now:
                del self._entries[key]
                self._expirations += 1
                return None
            self._entries.move_to_end(key)
            self._hits += 1
            return _CacheItem(
                value=dict(item.value),
                origin_version=item.origin_version,
                expires_at=item.expires_at,
            )

    def _fetch_and_populate(
        self, req: ReadWorkloadRequest, key: str, ttl: float
    ) -> tuple[dict[str, Any], int]:
        val, ver = self._workload.read_origin(req.tenant_id, req.namespace, req.resource_key)
        with self._cache_lock:
            self._misses += 1
            if key in self._entries:
                self._entries.move_to_end(key)
            elif len(self._entries) >= self._settings.max_entries:
                self._entries.popitem(last=False)
                self._evictions += 1
            self._entries[key] = _CacheItem(
                value=dict(val),
                origin_version=ver,
                expires_at=time.monotonic() + ttl,
            )
        return val, ver

    def update_origin(self, req: OriginUpdateRequest) -> OriginUpdateResponse:
        rec = self._workload.write_origin(req.tenant_id, req.namespace, req.resource_key, req.value)
        key = self._workload.build_key(req.tenant_id, req.namespace, req.resource_key)
        invalidated = False
        if not req.skip_invalidation:
            invalidated = self._remove_key(key) > 0
        self._logger.info(
            json.dumps(
                {
                    "event": "origin_updated",
                    "cache_key": key,
                    "origin_version": rec.version,
                    "invalidated": invalidated,
                }
            )
        )
        return OriginUpdateResponse(
            cache_key=key,
            origin_version=rec.version,
            cache_invalidated=invalidated,
            updated_at=rec.updated_at,
        )

    def invalidate(self, req: InvalidateCacheRequest) -> InvalidateResponse:
        if req.all_for_tenant:
            prefix = f"{req.tenant_id}:"
            with self._cache_lock:
                keys = [k for k in self._entries if k.startswith(prefix)]
                for k in keys:
                    del self._entries[k]
                self._invalidations += len(keys)
            return InvalidateResponse(removed_count=len(keys), scope=f"tenant:{req.tenant_id}")

        if not req.resource_key:
            raise CacheServiceError(
                422, "RESOURCE_KEY_REQUIRED", "resource_key required when all_for_tenant is false"
            )
        key = self._workload.build_key(req.tenant_id, req.namespace, req.resource_key)
        removed = self._remove_key(key)
        return InvalidateResponse(removed_count=removed, scope=key)

    def _remove_key(self, key: str) -> int:
        with self._cache_lock:
            if key in self._entries:
                del self._entries[key]
                self._invalidations += 1
                return 1
            return 0

    def metrics(self) -> CacheMetrics:
        with self._cache_lock:
            total = self._hits + self._misses
            hit_rate = round(self._hits / total, 4) if total > 0 else 0.0
            return CacheMetrics(
                cache_available=self._available,
                cache_enabled=self._settings.enabled,
                entries=len(self._entries),
                max_entries=self._settings.max_entries,
                hits=self._hits,
                misses=self._misses,
                hit_rate=hit_rate,
                evictions=self._evictions,
                expirations=self._expirations,
                invalidations=self._invalidations,
                fallbacks=self._fallbacks,
                origin_calls=self._workload.origin_calls(),
            )
