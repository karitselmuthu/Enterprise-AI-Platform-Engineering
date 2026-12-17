"""FastAPI control plane with Swagger summaries for Phase 04 State & Agent Memory."""

from config.settings import StateSettings
from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse
from handlers.storage_backend import SQLiteStateBackend, StorageError

from application.memory_service import MemoryService
from application.models import (
    DeleteResponse,
    MemoryEntry,
    MemoryPutRequest,
    MemoryType,
    ProbeStatus,
    RetentionSweepResult,
    StatePutRequest,
    StateRecord,
    StorageMetrics,
)
from application.state_service import StateService


def create_state_router(
    settings: StateSettings,
    backend: SQLiteStateBackend,
    state_service: StateService,
    memory_service: MemoryService,
) -> APIRouter:
    """Build APIRouter for durable state, agent memory, retention, and health probes."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 04 endpoint directory")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "backend": settings.backend,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "put_state": "PUT /state/{tenant_id}/{state_key}",
                    "get_state": "GET /state/{tenant_id}/{state_key}",
                    "delete_state": "DELETE /state/{tenant_id}/{state_key}",
                    "put_memory": "PUT /memory/{tenant_id}/{session_id}",
                    "list_memory": "GET /memory/{tenant_id}/{session_id}",
                    "erase_memory": "DELETE /memory/{tenant_id}/{session_id}",
                    "sweep": "POST /retention/sweep",
                    "metrics": "GET /metrics",
                },
            },
        )

    @router.get("/health", response_model=ProbeStatus, summary="Liveness probe")
    def health() -> ProbeStatus:
        return ProbeStatus(
            service=settings.phase_name,
            status="ok",
            checks={"service": "ok"},
            failover_active=backend.failover_active,
        )

    @router.get(
        "/ready",
        response_model=ProbeStatus,
        summary="Readiness probe (503 when primary and standby storage unavailable)",
    )
    def ready() -> JSONResponse:
        ready_ok = backend.is_ready()
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if ready_ok else "not_ready",
            checks={"storage": "ok" if ready_ok else "unavailable"},
            failover_active=backend.failover_active,
        )
        return JSONResponse(
            status_code=200 if ready_ok else 503,
            content=payload.model_dump(mode="json"),
        )

    @router.put(
        "/state/{tenant_id}/{state_key}",
        response_model=StateRecord,
        summary="Create or update durable state (enforces expected_version optimistic lock)",
        description=(
            "Pass expected_version=null to upsert unconditionally, expected_version=0 for "
            "create-only, or the current version for CAS updates (mismatch -> 409). "
            "Optional X-Tenant-ID header must match tenant_id (403 otherwise)."
        ),
    )
    def put_state(
        tenant_id: str,
        state_key: str,
        req: StatePutRequest,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            record = state_service.put_state(
                tenant_id, state_key, req, header_tenant_id=x_tenant_id
            )
            return JSONResponse(status_code=200, content=record.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/state/{tenant_id}/{state_key}",
        response_model=StateRecord,
        summary="Read durable state (returns 404 when missing or TTL expired)",
    )
    def get_state(
        tenant_id: str,
        state_key: str,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            record = state_service.get_state(tenant_id, state_key, header_tenant_id=x_tenant_id)
            return JSONResponse(status_code=200, content=record.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.delete(
        "/state/{tenant_id}/{state_key}",
        response_model=DeleteResponse,
        summary="[State-Mutating] Delete a specific state record permanently",
    )
    def delete_state(
        tenant_id: str,
        state_key: str,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            res = state_service.delete_state(tenant_id, state_key, header_tenant_id=x_tenant_id)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.put(
        "/memory/{tenant_id}/{session_id}",
        response_model=MemoryEntry,
        summary="Store or update session memory (sensitive fields redacted before persistence)",
    )
    def put_memory(
        tenant_id: str,
        session_id: str,
        req: MemoryPutRequest,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            entry = memory_service.put_memory(
                tenant_id, session_id, req, header_tenant_id=x_tenant_id
            )
            return JSONResponse(status_code=200, content=entry.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/memory/{tenant_id}/{session_id}",
        response_model=list[MemoryEntry],
        summary="List non-expired session memory entries (optional memory_type filter)",
    )
    def list_memory(
        tenant_id: str,
        session_id: str,
        memory_type: MemoryType | None = None,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            entries = memory_service.list_memory(
                tenant_id, session_id, memory_type=memory_type, header_tenant_id=x_tenant_id
            )
            return JSONResponse(
                status_code=200, content=[e.model_dump(mode="json") for e in entries]
            )
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.delete(
        "/memory/{tenant_id}/{session_id}",
        response_model=DeleteResponse,
        summary="[State-Mutating] Erase session memory entries (optionally filtered by memory_key)",
    )
    def erase_memory(
        tenant_id: str,
        session_id: str,
        memory_key: str | None = None,
        x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    ) -> JSONResponse:
        try:
            res = memory_service.erase_session_memory(
                tenant_id, session_id, memory_key=memory_key, header_tenant_id=x_tenant_id
            )
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/retention/sweep",
        response_model=RetentionSweepResult,
        summary="[State-Mutating] Purge all expired state and memory records",
    )
    def sweep_retention() -> JSONResponse:
        try:
            result = memory_service.sweep_expired()
            return JSONResponse(status_code=200, content=result.model_dump(mode="json"))
        except StorageError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/metrics",
        response_model=StorageMetrics,
        summary="Read active state and memory counts",
    )
    def metrics() -> StorageMetrics:
        state_cnt, mem_cnt = backend.counts()
        return StorageMetrics(
            active_state_records=state_cnt,
            active_memory_entries=mem_cnt,
            failover_active=backend.failover_active,
        )

    return router
