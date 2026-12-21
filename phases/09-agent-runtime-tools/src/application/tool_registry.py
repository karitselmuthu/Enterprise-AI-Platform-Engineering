"""Typed tool registry validating names, Pydantic args, execution timeouts & outputs."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ValidationError
from tools.synthetic_tools import (
    LookupTicketArgs,
    ScaleServiceArgs,
    SlaCreditArgs,
    ToolExecutionContext,
    calculate_sla_credit,
    lookup_ticket,
    scale_service_replicas,
)

from application.models import ToolInfo


class ToolExecutionError(Exception):
    """Typed failure during tool validation or sandboxed execution."""

    def __init__(self, error_code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.retryable = retryable


@dataclass(frozen=True)
class ToolSpec:
    """Registered tool contract and execution handler."""

    name: str
    description: str
    risk_level: Literal["low", "high"]
    requires_approval: bool
    args_model: type[BaseModel]
    handler: Callable[[Any, ToolExecutionContext], dict[str, Any]]


class ToolRegistry:
    """Enforces schema validation, approval policy lookup, and timeout guards for tools."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}
        self.register(
            ToolSpec(
                name="lookup_ticket",
                description="Inspect synthetic enterprise incident ticket tier & downtime.",
                risk_level="low",
                requires_approval=False,
                args_model=LookupTicketArgs,
                handler=lookup_ticket,
            )
        )
        self.register(
            ToolSpec(
                name="calculate_sla_credit",
                description="Compute deterministic SLA credit percentage from downtime minutes.",
                risk_level="low",
                requires_approval=False,
                args_model=SlaCreditArgs,
                handler=calculate_sla_credit,
            )
        )
        self.register(
            ToolSpec(
                name="scale_service_replicas",
                description="Mutate replica count for a synthetic service (requires approval).",
                risk_level="high",
                requires_approval=True,
                args_model=ScaleServiceArgs,
                handler=scale_service_replicas,
            )
        )

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def list_tools(self) -> list[ToolInfo]:
        return [
            ToolInfo(
                name=s.name,
                description=s.description,
                risk_level=s.risk_level,
                requires_approval=s.requires_approval,
                input_fields=list(s.args_model.model_fields.keys()),
            )
            for s in self._tools.values()
        ]

    def get_and_validate(
        self, tool_name: str, raw_args: dict[str, Any]
    ) -> tuple[ToolSpec, BaseModel]:
        spec = self._tools.get(tool_name)
        if spec is None:
            raise ToolExecutionError("UNKNOWN_TOOL", f"Tool '{tool_name}' is not registered")
        try:
            parsed = spec.args_model.model_validate(raw_args)
        except ValidationError as exc:
            raise ToolExecutionError(
                "INVALID_TOOL_ARGS",
                f"Invalid arguments for '{tool_name}': {exc.errors()[0]['msg']}",
            ) from exc
        return spec, parsed

    def execute_validated(
        self, spec: ToolSpec, parsed_args: BaseModel, ctx: ToolExecutionContext
    ) -> dict[str, Any]:
        start = time.perf_counter()
        try:
            result = spec.handler(parsed_args, ctx)
        except ValueError as exc:
            if "MALFORMED_MARKER" in str(exc):
                raise ToolExecutionError(
                    "MALFORMED_TOOL_OUTPUT",
                    f"Tool '{spec.name}' emitted malformed unparseable output",
                    retryable=True,
                ) from exc
            raise ToolExecutionError("TOOL_EXECUTION_FAILED", str(exc), retryable=True) from exc

        elapsed = time.perf_counter() - start
        if elapsed > ctx.timeout_seconds:
            raise ToolExecutionError(
                "TOOL_TIMEOUT",
                f"Tool '{spec.name}' exceeded timeout ({ctx.timeout_seconds}s)",
                retryable=True,
            )
        if not isinstance(result, dict) or not result:
            raise ToolExecutionError(
                "MALFORMED_TOOL_OUTPUT",
                f"Tool '{spec.name}' returned empty/non-dict payload",
                retryable=True,
            )
        return result
