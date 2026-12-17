"""Deterministic origin workload simulating measurable read latency."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from typing import Any


@dataclass
class OriginRecord:
    """Stored origin data record with monotonic version."""

    value: dict[str, Any]
    version: int
    updated_at: datetime


class DeterministicWorkload:
    """Deterministic origin store whose reads incur configurable compute/IO latency."""

    def __init__(
        self,
        origin_delay_ms: float = 15.0,
        origin_reader: Callable[[str, str, str], dict[str, Any]] | None = None,
    ) -> None:
        self._lock = Lock()
        self._origin_delay_ms = origin_delay_ms
        self._origin_reader = origin_reader
        self._store: dict[str, OriginRecord] = {}
        self._origin_calls = 0

    @staticmethod
    def build_key(tenant_id: str, namespace: str, resource_key: str) -> str:
        return f"{tenant_id}:{namespace}:{resource_key}"

    def set_delay_ms(self, delay_ms: float) -> None:
        with self._lock:
            self._origin_delay_ms = max(0.0, delay_ms)

    def write_origin(
        self, tenant_id: str, namespace: str, resource_key: str, value: dict[str, Any]
    ) -> OriginRecord:
        key = self.build_key(tenant_id, namespace, resource_key)
        with self._lock:
            prev = self._store.get(key)
            next_ver = (prev.version + 1) if prev is not None else 1
            rec = OriginRecord(value=dict(value), version=next_ver, updated_at=datetime.now(UTC))
            self._store[key] = rec
            return rec

    def read_origin(
        self, tenant_id: str, namespace: str, resource_key: str
    ) -> tuple[dict[str, Any], int]:
        """Simulate an expensive origin fetch or computation."""
        with self._lock:
            delay_s = self._origin_delay_ms / 1000.0
        if delay_s > 0:
            time.sleep(delay_s)

        if self._origin_reader is not None:
            with self._lock:
                self._origin_calls += 1
            fetched = self._origin_reader(tenant_id, namespace, resource_key)
            version = int(fetched.get("version", 1))
            val = dict(fetched.get("data", fetched))
            return val, version

        key = self.build_key(tenant_id, namespace, resource_key)
        with self._lock:
            self._origin_calls += 1
            rec = self._store.get(key)
            if rec is None:
                rec = OriginRecord(
                    value={
                        "tenant_id": tenant_id,
                        "namespace": namespace,
                        "resource_key": resource_key,
                        "computed": f"origin:{key}",
                    },
                    version=1,
                    updated_at=datetime.now(UTC),
                )
                self._store[key] = rec
            return dict(rec.value), rec.version

    def origin_calls(self) -> int:
        with self._lock:
            return self._origin_calls
