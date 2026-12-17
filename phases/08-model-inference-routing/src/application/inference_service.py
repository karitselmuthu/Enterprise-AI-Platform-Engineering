"""Inference orchestrator enforcing tenant budgets, RAG abstention, and usage records."""

import json
import time
from threading import Lock
from uuid import uuid4

from config.settings import InferenceSettings, ModelSpec
from platform_shared.logging import get_logger
from providers.base import ProviderError
from providers.mock_provider import MockModelProvider

from application.model_router import ModelRouter
from application.models import (
    InferenceRequest,
    InferenceResponse,
    ModelCatalogEntry,
    UsageRecord,
)


class InferenceServiceError(Exception):
    """Domain error mapped cleanly to HTTP error responses."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


def calculate_cost_usd(spec: ModelSpec, prompt_tokens: int, completion_tokens: int) -> float:
    """Compute USD inference cost from model pricing table."""
    in_cost = (prompt_tokens / 1000.0) * spec.input_cost_per_1k_usd
    out_cost = (completion_tokens / 1000.0) * spec.output_cost_per_1k_usd
    return round(in_cost + out_cost, 6)


class InferenceService:
    """Coordinates budget control, RAG abstention, routing, and normalized usage telemetry."""

    def __init__(
        self,
        settings: InferenceSettings,
        provider: MockModelProvider,
        router: ModelRouter,
    ) -> None:
        self._settings = settings
        self._provider = provider
        self._router = router
        self._logger = get_logger("08-model-inference-routing")
        self._lock = Lock()
        self._tenant_spend_usd: dict[str, float] = {}
        self._total_requests = 0
        self._fallback_count = 0
        self._abstention_count = 0
        self._failed_requests = 0
        self._total_tokens = 0
        self._total_cost_usd = 0.0

    def list_catalog(self) -> list[ModelCatalogEntry]:
        entries: list[ModelCatalogEntry] = []
        for mid, spec in self._settings.models.items():
            mode = self._provider.get_fault_mode(mid)
            entries.append(
                ModelCatalogEntry(
                    model_id=mid,
                    version=spec.version,
                    provider=spec.provider,
                    max_tokens_limit=spec.max_tokens_limit,
                    timeout_ms=spec.timeout_ms,
                    input_cost_per_1k_usd=spec.input_cost_per_1k_usd,
                    output_cost_per_1k_usd=spec.output_cost_per_1k_usd,
                    fault_mode=mode,
                    available=(spec.enabled and mode == "ok"),
                )
            )
        return entries

    def complete(self, req: InferenceRequest) -> InferenceResponse:
        start = time.perf_counter()
        request_id = f"inf-{uuid4().hex[:12]}"

        with self._lock:
            spent = self._tenant_spend_usd.get(req.tenant_id, 0.0)
            if spent >= self._settings.tenant_budget_limit_usd:
                self._failed_requests += 1
                raise InferenceServiceError(
                    402,
                    "BUDGET_EXHAUSTED",
                    f"Tenant '{req.tenant_id}' reached USD budget cap "
                    f"({self._settings.tenant_budget_limit_usd})",
                )

        # Grounded RAG safety (B-07): abstain cleanly if upstream RAG returned zero evidence.
        if req.rag_answered is False:
            rule = self._settings.routes[req.task_class]
            primary_id = req.preferred_model or rule.primary
            spec = self._settings.models[primary_id]
            elapsed = round((time.perf_counter() - start) * 1000.0, 3)
            with self._lock:
                self._total_requests += 1
                self._abstention_count += 1
            return InferenceResponse(
                request_id=request_id,
                tenant_id=req.tenant_id,
                task_class=req.task_class,
                requested_model=primary_id,
                routed_model=primary_id,
                model_version=spec.version,
                provider_name=spec.provider,
                output_text="Insufficient grounded evidence to answer this request.",
                abstained=True,
                abstention_reason="INSUFFICIENT_RAG_CONTEXT",
                citations=[],
                fallback_used=False,
                fallback_reason=None,
                attempt_history=[],
                usage=UsageRecord(
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    estimated_cost_usd=0.0,
                ),
                latency_ms=elapsed,
            )

        max_tokens = (
            req.max_tokens if req.max_tokens is not None else self._settings.default_max_tokens
        )
        try:
            routed = self._router.route_and_invoke(req, max_tokens=max_tokens)
        except ProviderError as exc:
            with self._lock:
                self._total_requests += 1
                self._failed_requests += 1
            raise InferenceServiceError(exc.status_code, exc.error_code, exc.message) from exc

        cost = calculate_cost_usd(
            routed.spec,
            routed.raw_result.prompt_tokens,
            routed.raw_result.completion_tokens,
        )
        total_toks = routed.raw_result.prompt_tokens + routed.raw_result.completion_tokens
        usage = UsageRecord(
            prompt_tokens=routed.raw_result.prompt_tokens,
            completion_tokens=routed.raw_result.completion_tokens,
            total_tokens=total_toks,
            estimated_cost_usd=cost,
        )

        with self._lock:
            self._total_requests += 1
            if routed.fallback_used:
                self._fallback_count += 1
            self._total_tokens += total_toks
            self._total_cost_usd = round(self._total_cost_usd + cost, 6)
            self._tenant_spend_usd[req.tenant_id] = round(
                self._tenant_spend_usd.get(req.tenant_id, 0.0) + cost, 6
            )

        elapsed = round((time.perf_counter() - start) * 1000.0, 3)
        self._logger.info(
            json.dumps(
                {
                    "event": "inference_completed",
                    "request_id": request_id,
                    "tenant_id": req.tenant_id,
                    "routed_model": routed.routed_model,
                    "fallback_used": routed.fallback_used,
                    "total_tokens": total_toks,
                    "estimated_cost_usd": cost,
                    "prompt_redacted": self._settings.redact_prompt_in_logs,
                }
            )
        )
        return InferenceResponse(
            request_id=request_id,
            tenant_id=req.tenant_id,
            task_class=req.task_class,
            requested_model=routed.requested_model,
            routed_model=routed.routed_model,
            model_version=routed.spec.version,
            provider_name=routed.spec.provider,
            output_text=routed.raw_result.output_text,
            abstained=False,
            abstention_reason=None,
            citations=list(req.citations),
            fallback_used=routed.fallback_used,
            fallback_reason=routed.fallback_reason,
            attempt_history=list(routed.attempt_history),
            usage=usage,
            latency_ms=elapsed,
        )

    def tenant_spend_usd(self, tenant_id: str) -> float:
        with self._lock:
            return self._tenant_spend_usd.get(tenant_id, 0.0)

    def metrics_snapshot(self) -> dict[str, int | float]:
        available = sum(1 for item in self.list_catalog() if item.available)
        with self._lock:
            return {
                "available_models": available,
                "total_requests": self._total_requests,
                "fallback_count": self._fallback_count,
                "abstention_count": self._abstention_count,
                "failed_requests": self._failed_requests,
                "total_tokens_consumed": self._total_tokens,
                "total_cost_usd": self._total_cost_usd,
            }
