"""Unit tests for header, size, JSON, and schema validation."""

import json

import pytest
from handlers.error_handler import ValidationGatewayError
from handlers.validation import RequestValidator


@pytest.mark.unit
def test_valid_payload_passes_validation(gateway_settings) -> None:
    validator = RequestValidator(gateway_settings)
    body = json.dumps(
        {
            "tenant_id": "acme-fin",
            "actor_id": "analyst-01",
            "category": "knowledge-query",
            "payload": {"question": "What is Phase 01?"},
        }
    ).encode("utf-8")
    req = validator.validate("application/json", str(len(body)), body)
    assert req.tenant_id == "acme-fin"
    assert req.category == "knowledge-query"


@pytest.mark.unit
def test_invalid_content_type_returns_415(gateway_settings) -> None:
    validator = RequestValidator(gateway_settings)
    with pytest.raises(ValidationGatewayError) as exc:
        validator.validate("text/plain", "2", b"{}")
    assert exc.value.status_code == 415


@pytest.mark.unit
def test_oversized_payload_returns_413(gateway_settings) -> None:
    validator = RequestValidator(gateway_settings)
    oversized = b"x" * (gateway_settings.max_payload_bytes + 1)
    with pytest.raises(ValidationGatewayError) as exc:
        validator.validate("application/json", None, oversized)
    assert exc.value.status_code == 413


@pytest.mark.unit
def test_malformed_json_returns_400(gateway_settings) -> None:
    validator = RequestValidator(gateway_settings)
    with pytest.raises(ValidationGatewayError) as exc:
        validator.validate("application/json", None, b"{bad-json")
    assert exc.value.status_code == 400


@pytest.mark.unit
def test_extra_fields_or_unknown_category_returns_422(gateway_settings) -> None:
    validator = RequestValidator(gateway_settings)
    body = json.dumps(
        {
            "tenant_id": "acme-fin",
            "actor_id": "u1",
            "category": "unknown",
            "payload": {},
        }
    ).encode("utf-8")
    with pytest.raises(ValidationGatewayError) as exc:
        validator.validate("application/json", None, body)
    assert exc.value.status_code == 422
