"""Policy-driven model router handling primary selection and ordered fallback chains."""

from dataclasses import dataclass

from config.settings import InferenceSettings, ModelSpec
from providers.base import ModelProvider, ProviderError, ProviderInvokeInput, ProviderRawResult

from application.models import AttemptOutcome, InferenceRequest


@dataclass(frozen=True)
class RoutingResult:
    """Outcome from routing across primary and fallback candidates."""

    requested_model: str
    routed_model: str
    spec: ModelSpec
    raw_result: ProviderRawResult
    fallback_used: bool
    fallback_reason: str | None
    attempt_history: tuple[AttemptOutcome, ...]


class ModelRouter:
    """Selects primary model from policy and executes approved fallback transitions."""

    def __init__(self, settings: InferenceSettings, provider: ModelProvider) -> None:
        self._settings = settings
        self._provider = provider

    def resolve_candidates(self, req: InferenceRequest) -> tuple[str, list[str]]:
        rule = self._settings.routes.get(req.task_class)
        if rule is None:
            raise ProviderError(
                422, "UNKNOWN_TASK_CLASS", f"Unsupported task_class '{req.task_class}'"
            )

        primary = req.preferred_model if req.preferred_model is not None else rule.primary
        candidates = [primary]
        allow_fb = (
            req.allow_fallback
            if req.allow_fallback is not None
            else self._settings.allow_fallback_default
        )
        if allow_fb:
            # Preserve approved fallback order, avoiding duplicates with explicit primary override.
            for fb in rule.fallback_chain:
                if fb not in candidates:
                    candidates.append(fb)
            if req.preferred_model is not None and rule.primary not in candidates:
                candidates.append(rule.primary)
        return primary, candidates

    def route_and_invoke(self, req: InferenceRequest, max_tokens: int) -> RoutingResult:
        requested_model, candidates = self.resolve_candidates(req)
        history: list[AttemptOutcome] = []
        first_error: ProviderError | None = None

        for idx, model_id in enumerate(candidates):
            spec = self._settings.models.get(model_id)
            if spec is None or not spec.enabled:
                history.append(
                    AttemptOutcome(model_id=model_id, status="SKIPPED", error_code="DISABLED")
                )
                continue

            if max_tokens > spec.max_tokens_limit:
                err = ProviderError(
                    422,
                    "MAX_TOKENS_EXCEEDED",
                    f"max_tokens ({max_tokens}) exceeds {model_id} limit ({spec.max_tokens_limit})",
                )
                if len(candidates) == 1:
                    raise err
                if first_error is None:
                    first_error = err
                history.append(
                    AttemptOutcome(
                        model_id=model_id, status="FAILED", error_code=err.error_code
                    )
                )
                continue

            payload = ProviderInvokeInput(
                prompt=req.prompt,
                max_tokens=max_tokens,
                context_chunks=tuple(req.context_chunks),
                request_timeout_ms=self._settings.request_timeout_ms,
            )
            try:
                raw = self._provider.invoke(model_id, payload, spec)
                history.append(AttemptOutcome(model_id=model_id, status="SUCCEEDED"))
                return RoutingResult(
                    requested_model=requested_model,
                    routed_model=model_id,
                    spec=spec,
                    raw_result=raw,
                    fallback_used=idx > 0,
                    fallback_reason=first_error.error_code if first_error is not None else None,
                    attempt_history=tuple(history),
                )
            except ProviderError as exc:
                if first_error is None:
                    first_error = exc
                history.append(
                    AttemptOutcome(model_id=model_id, status="FAILED", error_code=exc.error_code)
                )

        if first_error is not None:
            raise first_error
        raise ProviderError(503, "NO_AVAILABLE_MODEL", "No enabled model could serve request")
