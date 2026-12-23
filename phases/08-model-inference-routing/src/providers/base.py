"""Provider-neutral inference protocol and error hierarchy."""

from dataclasses import dataclass
from typing import Protocol

from application.models import FaultMode
from config.settings import ModelSpec


class ProviderError(Exception):
    """Typed provider failure eligible for policy fallback or HTTP error mapping."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass(frozen=True)
class ProviderInvokeInput:
    """Normalized prompt + grounding context delivered to a provider adapter."""

    prompt: str
    max_tokens: int
    context_chunks: tuple[str, ...]
    request_timeout_ms: float


@dataclass(frozen=True)
class ProviderRawResult:
    """Normalized raw output and token counts returned by a provider adapter."""

    output_text: str
    prompt_tokens: int
    completion_tokens: int


class ModelProvider(Protocol):
    """Abstract model provider contract satisfied by Mock and Bedrock adapters."""

    def set_fault_mode(self, model_id: str, mode: FaultMode) -> None: ...

    def get_fault_mode(self, model_id: str) -> FaultMode: ...

    def is_model_available(self, model_id: str) -> bool: ...

    def invoke(
        self, model_id: str, payload: ProviderInvokeInput, spec: ModelSpec
    ) -> ProviderRawResult: ...
