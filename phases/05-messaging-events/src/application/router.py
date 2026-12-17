"""FastAPI control plane with Swagger summaries for Phase 05 Messaging & Events."""

from config.settings import MessagingSettings
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from handlers.idempotency import IdempotencyLedger
from handlers.queue_broker import BrokerError, InMemorySQSBroker

from application.consumer import EventConsumer
from application.models import (
    ConsumeBatchResult,
    ConsumeRequest,
    ProbeStatus,
    PublishMessageRequest,
    PublishResult,
    QueueMetrics,
    ReplayDlqRequest,
    ReplayResult,
)
from application.publisher import EventPublisher


def create_messaging_router(
    settings: MessagingSettings,
    broker: InMemorySQSBroker,
    ledger: IdempotencyLedger,
    publisher: EventPublisher,
    consumer: EventConsumer,
) -> APIRouter:
    """Build APIRouter for Phase 05 publishing, consumption, DLQ replay, and probes."""
    router = APIRouter()

    @router.get("/", summary="Service metadata and Phase 05 endpoint directory")
    async def root() -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "service": settings.phase_name,
                "queue": settings.queue_name,
                "dlq": settings.dlq_name,
                "endpoints": {
                    "docs": "/docs",
                    "health": "/health",
                    "ready": "/ready",
                    "publish": "POST /messages/publish",
                    "consume": "POST /messages/consume",
                    "expire_visibility": "POST /queue/expire-visibility",
                    "list_dlq": "GET /dlq",
                    "replay_dlq": "POST /dlq/replay",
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
        )

    @router.get(
        "/ready",
        response_model=ProbeStatus,
        summary="Readiness probe (503 when message broker unavailable)",
    )
    def ready() -> JSONResponse:
        ok = broker.is_available()
        payload = ProbeStatus(
            service=settings.phase_name,
            status="ready" if ok else "not_ready",
            checks={"broker": "ok" if ok else "unavailable"},
        )
        return JSONResponse(status_code=200 if ok else 503, content=payload.model_dump(mode="json"))

    @router.post(
        "/messages/publish",
        response_model=PublishResult,
        summary="Publish event to SQS queue (set duplicate_count > 1 to test idempotency)",
        description=(
            "Enqueues one or more message copies sharing idempotency_key. Returns 202 Accepted. "
            "Use simulate_poison=true or simulate_crash_before_ack=true for failure tests."
        ),
    )
    def publish_message(req: PublishMessageRequest) -> JSONResponse:
        try:
            res = publisher.publish(req)
            return JSONResponse(status_code=202, content=res.model_dump(mode="json"))
        except BrokerError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/messages/consume",
        response_model=ConsumeBatchResult,
        summary="Poll ready messages and process idempotently",
        description=(
            "Leases visible messages, applies business side effects at most once per "
            "(tenant_id, idempotency_key), schedules retries on transient faults, and sends "
            "poison or retry-exhausted items to the DLQ."
        ),
    )
    def consume_messages(req: ConsumeRequest | None = None) -> JSONResponse:
        try:
            res = consumer.consume_batch(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except BrokerError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.post(
        "/queue/expire-visibility",
        summary="[Fault Injection] Force expire all unacknowledged in-flight visibility leases",
    )
    def expire_visibility() -> JSONResponse:
        moved = broker.expire_visibility(force=True)
        return JSONResponse(status_code=200, content={"requeued_or_dlq_moved": moved})

    @router.get("/dlq", summary="Inspect messages quarantined in Dead-Letter Queue")
    def list_dlq() -> JSONResponse:
        return JSONResponse(status_code=200, content={"messages": broker.list_dlq()})

    @router.post(
        "/dlq/replay",
        response_model=ReplayResult,
        summary="[State-Mutating] Replay quarantined DLQ messages back into main queue",
    )
    def replay_dlq(req: ReplayDlqRequest | None = None) -> JSONResponse:
        try:
            res = consumer.replay_dlq(req)
            return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
        except BrokerError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"error_code": exc.error_code, "message": exc.message},
            )

    @router.get(
        "/metrics",
        response_model=QueueMetrics,
        summary="Read queue depths and deduplication metrics",
    )
    def metrics() -> QueueMetrics:
        ready_d, inflight_d, dlq_d = broker.snapshot_depths()
        return QueueMetrics(
            ready_depth=ready_d,
            inflight_depth=inflight_d,
            dlq_depth=dlq_d,
            business_outcomes_applied=ledger.outcome_count(),
            duplicates_prevented=ledger.duplicates_prevented(),
        )

    return router
