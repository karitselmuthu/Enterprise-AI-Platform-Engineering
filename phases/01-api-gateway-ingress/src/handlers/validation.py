"""Header, size, JSON syntax, and Pydantic payload validation."""

import json

from application.models import GatewayRequest
from config.settings import GatewaySettings
from pydantic import ValidationError as PydanticValidationError

from handlers.error_handler import ValidationGatewayError


class RequestValidator:
    """Validate inbound HTTP headers, byte size, JSON structure, and schema."""

    def __init__(self, settings: GatewaySettings) -> None:
        self._max_payload_bytes = settings.max_payload_bytes

    def validate(
        self,
        content_type: str | None,
        content_length: str | None,
        raw_body: bytes,
    ) -> GatewayRequest:
        """Run ordered ingress validations and return a typed GatewayRequest."""
        self._validate_content_type(content_type)
        self._validate_size(content_length, raw_body)
        parsed = self._parse_json(raw_body)
        try:
            return GatewayRequest.model_validate(parsed)
        except PydanticValidationError as exc:
            first = exc.errors()[0] if exc.errors() else {"msg": "Invalid request payload"}
            loc = ".".join(str(part) for part in first.get("loc", ()))
            detail = f"{loc}: {first.get('msg')}" if loc else str(first.get("msg"))
            raise ValidationGatewayError(
                message=f"Schema validation failed: {detail}",
                status_code=422,
                error_code="SCHEMA_VALIDATION_ERROR",
            ) from exc

    @staticmethod
    def _validate_content_type(content_type: str | None) -> None:
        if not content_type or "application/json" not in content_type.lower():
            raise ValidationGatewayError(
                message="Content-Type header must be application/json",
                status_code=415,
                error_code="INVALID_CONTENT_TYPE",
            )

    def _validate_size(self, content_length: str | None, raw_body: bytes) -> None:
        if content_length is not None:
            try:
                declared = int(content_length)
            except ValueError as exc:
                raise ValidationGatewayError(
                    message="Invalid Content-Length header",
                    status_code=400,
                    error_code="INVALID_CONTENT_LENGTH",
                ) from exc
            if declared > self._max_payload_bytes:
                raise ValidationGatewayError(
                    message=f"Payload exceeds maximum allowed {self._max_payload_bytes} bytes",
                    status_code=413,
                    error_code="PAYLOAD_TOO_LARGE",
                )
        if len(raw_body) > self._max_payload_bytes:
            raise ValidationGatewayError(
                message=f"Payload exceeds maximum allowed {self._max_payload_bytes} bytes",
                status_code=413,
                error_code="PAYLOAD_TOO_LARGE",
            )

    @staticmethod
    def _parse_json(raw_body: bytes) -> dict:
        if not raw_body:
            raise ValidationGatewayError(
                message="Request body must not be empty",
                status_code=400,
                error_code="MALFORMED_JSON",
            )
        try:
            decoded = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationGatewayError(
                message=f"Malformed JSON payload: {exc}",
                status_code=400,
                error_code="MALFORMED_JSON",
            ) from exc
        if not isinstance(decoded, dict):
            raise ValidationGatewayError(
                message="JSON root payload must be an object",
                status_code=422,
                error_code="SCHEMA_VALIDATION_ERROR",
            )
        return decoded
