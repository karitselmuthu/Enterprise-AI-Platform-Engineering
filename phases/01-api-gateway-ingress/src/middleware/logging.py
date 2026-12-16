"""Structured JSON logger with automatic secret/credential redaction."""

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from middleware.correlation import get_correlation_id

REDACTED = "[REDACTED]"


def redact_mapping(data: Any, redact_keys: tuple[str, ...]) -> Any:
    """Recursively redact sensitive keys in dictionaries and lists."""
    if isinstance(data, dict):
        sanitized: dict[str, Any] = {}
        for key, value in data.items():
            key_lower = str(key).lower()
            if any(marker in key_lower for marker in redact_keys):
                sanitized[key] = REDACTED
            else:
                sanitized[key] = redact_mapping(value, redact_keys)
        return sanitized
    if isinstance(data, list):
        return [redact_mapping(item, redact_keys) for item in data]
    if isinstance(data, str) and data.lower().startswith("bearer "):
        return "Bearer [REDACTED]"
    return data


class GatewayLogger:
    """Resilient JSON logger enforcing correlation IDs and secret redaction."""

    def __init__(
        self,
        name: str = "phase01.gateway",
        level: str = "INFO",
        redact_keys: tuple[str, ...] = (
            "authorization",
            "token",
            "password",
            "secret",
            "api_key",
            "credentials",
        ),
        fail_open: bool = True,
        sink: Callable[[str], None] | None = None,
    ) -> None:
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)
        self._logger.propagate = False
        self._redact_keys = redact_keys
        self._fail_open = fail_open
        self._sink = sink
        self.logging_errors = 0

    def emit(self, level: str, event: str, **fields: Any) -> dict[str, Any] | None:
        """Emit a single JSON log line while shielding sensitive values."""
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": level.upper(),
            "event": event,
            "correlation_id": fields.pop("correlation_id", None) or get_correlation_id(),
            **redact_mapping(fields, self._redact_keys),
        }
        line = json.dumps(record, default=str)
        try:
            if self._sink is not None:
                self._sink(line)
            else:
                log_fn = getattr(self._logger, level.lower(), self._logger.info)
                log_fn(line)
        except Exception:
            self.logging_errors += 1
            if not self._fail_open:
                raise
            return None
        return record
