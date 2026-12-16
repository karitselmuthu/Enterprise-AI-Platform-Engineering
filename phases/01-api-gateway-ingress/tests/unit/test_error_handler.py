"""Unit tests for centralized error mapping, redaction, and correlation."""

import json

import pytest
from handlers.error_handler import (
    BackendTimeoutError,
    BackendUnavailableError,
    RateLimitError,
    error_to_http_response,
)
from middleware.correlation import resolve_correlation_id
from middleware.logging import GatewayLogger, redact_mapping


@pytest.mark.unit
def test_error_envelope_mapping_and_headers() -> None:
    resp_429 = error_to_http_response(
        RateLimitError(12), correlation_id="corr-1", request_id="req-1"
    )
    assert resp_429.status_code == 429
    assert resp_429.headers["Retry-After"] == "12"
    assert resp_429.headers["X-Correlation-ID"] == "corr-1"
    body = json.loads(resp_429.body.decode("utf-8"))
    assert body["retryable"] is True
    assert body["error_code"] == "RATE_LIMIT_EXCEEDED"

    resp_503 = error_to_http_response(BackendUnavailableError(), correlation_id="corr-2")
    resp_504 = error_to_http_response(BackendTimeoutError(), correlation_id="corr-3")
    assert resp_503.status_code == 503
    assert resp_504.status_code == 504


@pytest.mark.unit
def test_correlation_id_sanitization_and_redaction() -> None:
    assert resolve_correlation_id("trace-123_abc") == "trace-123_abc"
    assert resolve_correlation_id("bad header with spaces!") != "bad header with spaces!"

    redacted = redact_mapping(
        {"authorization": "Bearer secret-jwt", "nested": {"api_key": "xyz", "ok": "visible"}},
        ("authorization", "api_key"),
    )
    assert redacted["authorization"] == "[REDACTED]"
    assert redacted["nested"]["api_key"] == "[REDACTED]"
    assert redacted["nested"]["ok"] == "visible"


@pytest.mark.unit
def test_logger_fail_open_policy() -> None:
    def broken_sink(_line: str) -> None:
        raise OSError("disk full")

    logger = GatewayLogger(fail_open=True, sink=broken_sink)
    assert logger.emit("INFO", "test_event") is None
    assert logger.logging_errors == 1
