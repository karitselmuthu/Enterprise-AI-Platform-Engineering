"""Document validation and pure-Python parsing for Phase 07 RAG ingestion."""

import hashlib
import json
from dataclasses import dataclass

SUPPORTED_CONTENT_TYPES: frozenset[str] = frozenset(
    {"text/plain", "text/markdown", "application/json"}
)


class DocumentValidationError(Exception):
    """Raised when an input document violates format, size, or integrity rules."""

    def __init__(self, status_code: int, error_code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message


@dataclass(frozen=True)
class ParsedDocument:
    """Normalized plain-text representation and integrity digest of an input file."""

    normalized_text: str
    content_sha256: str
    byte_length: int


def compute_sha256(content: str) -> str:
    """Compute hex SHA-256 digest over UTF-8 text."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def parse_document(
    content: str,
    content_type: str,
    max_file_bytes: int,
    simulate_corrupt: bool = False,
) -> ParsedDocument:
    """Validate document bytes, content type, and extract normalized plain text."""
    if simulate_corrupt:
        raise DocumentValidationError(
            422, "CORRUPT_DOCUMENT", "Document failed structural integrity check"
        )

    normalized_type = content_type.split(";")[0].strip().lower()
    if normalized_type not in SUPPORTED_CONTENT_TYPES:
        raise DocumentValidationError(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            f"Unsupported content_type '{content_type}'. Allowed: text/plain, text/markdown, "
            "application/json",
        )

    raw_bytes = content.encode("utf-8")
    if len(raw_bytes) > max_file_bytes:
        raise DocumentValidationError(
            413,
            "PAYLOAD_TOO_LARGE",
            f"Document size ({len(raw_bytes)} bytes) exceeds max_file_bytes ({max_file_bytes})",
        )

    stripped = content.strip()
    if not stripped:
        raise DocumentValidationError(422, "EMPTY_DOCUMENT", "Document content cannot be empty")

    if normalized_type == "application/json":
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise DocumentValidationError(
                422, "MALFORMED_JSON_DOCUMENT", f"Corrupt JSON document: {exc}"
            ) from exc
        extracted = _flatten_json(parsed).strip()
        if not extracted:
            raise DocumentValidationError(
                422, "EMPTY_DOCUMENT", "JSON document contains no indexable text"
            )
        text = extracted
    elif normalized_type == "text/markdown":
        lines = [line.lstrip("# ").rstrip() for line in stripped.splitlines()]
        text = " ".join(part for part in (line.strip() for line in lines) if part)
    else:
        text = " ".join(stripped.split())

    return ParsedDocument(
        normalized_text=text,
        content_sha256=compute_sha256(text),
        byte_length=len(raw_bytes),
    )


def _flatten_json(value: object) -> str:
    if isinstance(value, dict):
        parts = [f"{k}: {_flatten_json(v)}" for k, v in value.items()]
        return ". ".join(parts)
    if isinstance(value, list):
        return ", ".join(_flatten_json(item) for item in value)
    if value is None:
        return ""
    return str(value)
