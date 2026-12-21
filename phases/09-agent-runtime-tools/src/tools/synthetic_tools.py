"""Bounded synthetic tools with strict Pydantic input schemas and fault hooks."""

import time
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LookupTicketArgs(BaseModel):
    """Input schema for read-only support ticket inspection."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(..., pattern=r"^INC-[0-9]{4}$")


class SlaCreditArgs(BaseModel):
    """Input schema for SLA credit calculation."""

    model_config = ConfigDict(extra="forbid")

    tier: Literal["gold", "silver"]
    downtime_minutes: int = Field(..., ge=0, le=1440)


class ScaleServiceArgs(BaseModel):
    """Input schema for consequential capacity scaling action (requires approval)."""

    model_config = ConfigDict(extra="forbid")

    service_name: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    replicas: int = Field(..., ge=1, le=10)


@dataclass(frozen=True)
class ToolExecutionContext:
    """Per-run execution controls and fault-injection knobs."""

    tenant_id: str
    simulate_timeout: bool = False
    simulate_malformed_output: bool = False
    timeout_seconds: float = 0.25


_TICKETS: dict[str, dict[str, Any]] = {
    "INC-1042": {
        "ticket_id": "INC-1042",
        "tier": "gold",
        "downtime_minutes": 45,
        "severity": "P1",
    },
    "INC-2088": {
        "ticket_id": "INC-2088",
        "tier": "silver",
        "downtime_minutes": 20,
        "severity": "P2",
    },
}


def lookup_ticket(args: LookupTicketArgs, ctx: ToolExecutionContext) -> dict[str, Any]:
    """Return synthetic enterprise incident ticket metadata."""
    _apply_faults(ctx)
    record = _TICKETS.get(
        args.ticket_id,
        {"ticket_id": args.ticket_id, "tier": "silver", "downtime_minutes": 15, "severity": "P3"},
    )
    return dict(record)


def calculate_sla_credit(args: SlaCreditArgs, ctx: ToolExecutionContext) -> dict[str, Any]:
    """Compute SLA credit percentage from outage minutes and tier."""
    _apply_faults(ctx)
    if args.downtime_minutes == 0:
        pct = 0
    elif args.tier == "gold":
        pct = 25 if args.downtime_minutes >= 60 else 10
    else:
        pct = 15 if args.downtime_minutes >= 60 else 5
    return {"tier": args.tier, "downtime_minutes": args.downtime_minutes, "credit_percent": pct}


def scale_service_replicas(args: ScaleServiceArgs, ctx: ToolExecutionContext) -> dict[str, Any]:
    """Simulate consequential service scaling mutation after operator approval."""
    _apply_faults(ctx)
    return {
        "tenant_id": ctx.tenant_id,
        "service_name": args.service_name,
        "replicas": args.replicas,
        "applied": True,
    }


def _apply_faults(ctx: ToolExecutionContext) -> None:
    if ctx.simulate_timeout:
        time.sleep(ctx.timeout_seconds + 0.05)
    if ctx.simulate_malformed_output:
        raise ValueError("MALFORMED_MARKER")
