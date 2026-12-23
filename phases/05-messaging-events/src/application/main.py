"""FastAPI entrypoint and component wiring for Phase 05 Messaging & Events."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from config.settings import MessagingSettings, load_messaging_settings
from fastapi import FastAPI
from handlers.idempotency import IdempotencyLedger, IdempotencyStore
from handlers.queue_broker import InMemorySQSBroker, QueueBroker, SQSEventBroker

from application.consumer import EventConsumer
from application.models import EventEnvelope
from application.publisher import EventPublisher
from application.router import create_messaging_router


@dataclass
class MessagingContainer:
    """Holds live Phase 05 broker, ledger, publisher, and consumer components."""

    settings: MessagingSettings
    broker: QueueBroker
    ledger: IdempotencyLedger
    publisher: EventPublisher
    consumer: EventConsumer


def create_messaging_app(
    settings: MessagingSettings | None = None,
    side_effect_callback: Callable[[EventEnvelope], dict[str, Any]] | None = None,
    broker: QueueBroker | None = None,
    idempotency_store: IdempotencyStore | None = None,
) -> FastAPI:
    """Initialize and wire the Phase 05 FastAPI messaging service."""
    cfg = settings or load_messaging_settings()
    if broker is None:
        broker = (
            SQSEventBroker(cfg)
            if cfg.backend == "sqs"
            else InMemorySQSBroker(cfg)
        )
    ledger = IdempotencyLedger(
        side_effect_callback=side_effect_callback,
        store=idempotency_store,
        settings=cfg,
    )
    publisher = EventPublisher(cfg, broker)
    consumer = EventConsumer(cfg, broker, ledger)

    app = FastAPI(
        title="Enterprise AI Platform — Phase 05 Messaging & Event Processing",
        version="0.5.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.state.container = MessagingContainer(
        settings=cfg,
        broker=broker,
        ledger=ledger,
        publisher=publisher,
        consumer=consumer,
    )
    app.include_router(create_messaging_router(cfg, broker, ledger, publisher, consumer))
    return app


app = create_messaging_app()
