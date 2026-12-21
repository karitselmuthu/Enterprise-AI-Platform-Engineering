"""Planner abstraction supporting synthetic defaults and Phase 08 inference hooks."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock

from application.models import AgentStepTrace, PlannedAction

TICKET_PATTERN = re.compile(r"INC-[0-9]{4}")


class PlannerError(Exception):
    """Raised when the backing model planner is unavailable."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass(frozen=True)
class PlannerStepInput:
    """Context passed into the planner at each loop iteration."""

    tenant_id: str
    goal: str
    step_index: int
    trace: tuple[AgentStepTrace, ...]


class DefaultSyntheticPlanner:
    """Deterministic multi-step synthetic planner for standalone Phase 09 testing."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._available = True

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def plan_next(
        self,
        ctx: PlannerStepInput,
        scripted_steps: list[PlannedAction] | None = None,
    ) -> PlannedAction:
        if not self.is_available():
            raise PlannerError(503, "MODEL_UNAVAILABLE", "Agent planner model endpoint unavailable")

        if scripted_steps is not None:
            if ctx.step_index < len(scripted_steps):
                return scripted_steps[ctx.step_index]
            return PlannedAction(
                action_type="FINAL_ANSWER",
                answer_text=f"Completed {len(ctx.trace)} step(s) for goal: {ctx.goal}",
            )

        lower = ctx.goal.lower()
        ticket_match = TICKET_PATTERN.search(ctx.goal)

        # Consequential scale request -> triggers AWAITING_APPROVAL
        if "scale" in lower and ctx.step_index == 0:
            rep_match = re.search(r"\b([1-9]|10)\b", ctx.goal)
            replicas = int(rep_match.group(1)) if rep_match else 4
            return PlannedAction(
                action_type="CALL_TOOL",
                tool_name="scale_service_replicas",
                args={"service_name": "inference-api", "replicas": replicas},
            )

        # Multi-tool flow: lookup_ticket -> calculate_sla_credit -> FINAL_ANSWER
        if ticket_match and "sla" in lower and "credit" in lower:
            if ctx.step_index == 0:
                return PlannedAction(
                    action_type="CALL_TOOL",
                    tool_name="lookup_ticket",
                    args={"ticket_id": ticket_match.group(0)},
                )
            if ctx.step_index == 1 and ctx.trace and ctx.trace[-1].tool_name == "lookup_ticket":
                obs = ctx.trace[-1].observation
                return PlannedAction(
                    action_type="CALL_TOOL",
                    tool_name="calculate_sla_credit",
                    args={
                        "tier": obs.get("tier", "gold"),
                        "downtime_minutes": obs.get("downtime_minutes", 30),
                    },
                )
            credit = ctx.trace[-1].observation.get("credit_percent", 0) if ctx.trace else 0
            return PlannedAction(
                action_type="FINAL_ANSWER",
                answer_text=(
                    f"Ticket {ticket_match.group(0)} eligible for {credit}% SLA credit."
                ),
            )

        # Single-tool flow: lookup_ticket -> FINAL_ANSWER
        if ticket_match:
            if ctx.step_index == 0:
                return PlannedAction(
                    action_type="CALL_TOOL",
                    tool_name="lookup_ticket",
                    args={"ticket_id": ticket_match.group(0)},
                )
            obs = ctx.trace[-1].observation if ctx.trace else {}
            return PlannedAction(
                action_type="FINAL_ANSWER",
                answer_text=f"Ticket {ticket_match.group(0)} status: tier={obs.get('tier')}.",
            )

        # Completed tool (e.g. after scale approval) -> finalize
        if ctx.trace:
            last = ctx.trace[-1]
            return PlannedAction(
                action_type="FINAL_ANSWER",
                answer_text=f"Goal completed after tool {last.tool_name}: {last.observation}",
            )

        # No-tool direct response
        return PlannedAction(
            action_type="FINAL_ANSWER",
            answer_text=f"Direct agent response (0 tools): {ctx.goal}",
        )


PlannerCallback = Callable[[PlannerStepInput], PlannedAction]
