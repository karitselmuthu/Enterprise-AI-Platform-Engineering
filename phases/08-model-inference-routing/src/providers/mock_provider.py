"""Deterministic fault-injectable mock model provider for local & CI validation."""

import json
import time
from threading import Lock

from application.models import FaultMode
from config.settings import ModelSpec

from providers.base import ProviderError, ProviderInvokeInput, ProviderRawResult


class MockModelProvider:
    """Simulates multi-tier foundation models, token consumption, and failure modes locally."""

    def __init__(self, model_ids: tuple[str, ...]) -> None:
        self._lock = Lock()
        self._faults: dict[str, FaultMode] = {mid: "ok" for mid in model_ids}

    def set_fault_mode(self, model_id: str, mode: FaultMode) -> None:
        with self._lock:
            self._faults[model_id] = mode

    def get_fault_mode(self, model_id: str) -> FaultMode:
        with self._lock:
            return self._faults.get(model_id, "ok")

    def is_model_available(self, model_id: str) -> bool:
        return self.get_fault_mode(model_id) == "ok"

    def invoke(
        self, model_id: str, payload: ProviderInvokeInput, spec: ModelSpec
    ) -> ProviderRawResult:
        mode = self.get_fault_mode(model_id)
        if mode == "unavailable":
            raise ProviderError(503, "PROVIDER_UNAVAILABLE", f"Model '{model_id}' is unavailable")
        if mode == "throttled":
            raise ProviderError(429, "PROVIDER_THROTTLED", f"Model '{model_id}' rate-limited")
        if mode == "timeout":
            raise ProviderError(
                504,
                "PROVIDER_TIMEOUT",
                f"Model '{model_id}' exceeded {min(spec.timeout_ms, payload.request_timeout_ms)}ms",
            )
        if mode == "malformed":
            raise ProviderError(
                502,
                "MALFORMED_MODEL_OUTPUT",
                f"Model '{model_id}' returned unparseable completion JSON",
            )

        if spec.simulated_latency_ms > 0:
            time.sleep(spec.simulated_latency_ms / 1000.0)

        ctx_words = sum(len(c.split()) for c in payload.context_chunks)
        prompt_words = max(4, len(payload.prompt.split()) + ctx_words)
        if payload.context_chunks:
            preview = payload.context_chunks[0][:140]
            body = {
                "model_tier": model_id,
                "grounded": True,
                "summary": (
                    f"[{spec.version}] Grounded response based on retrieved evidence: {preview}"
                ),
            }
        else:
            body = {
                "model_tier": model_id,
                "grounded": False,
                "summary": f"[{spec.version}] Completed prompt: {payload.prompt[:80]}",
            }
        rendered = body["summary"] if isinstance(body["summary"], str) else json.dumps(body)
        # Bound output roughly to max_tokens words/chunks cleanly.
        words = rendered.split()
        if len(words) > payload.max_tokens:
            words = words[: payload.max_tokens]
        completion_tokens = max(8, min(payload.max_tokens, len(words) * 2))
        return ProviderRawResult(
            output_text=" ".join(words),
            prompt_tokens=prompt_words,
            completion_tokens=completion_tokens,
        )
