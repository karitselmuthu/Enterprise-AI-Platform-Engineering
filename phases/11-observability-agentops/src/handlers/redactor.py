"""Sensitive data sanitization for telemetry attributes and log strings."""

import re
from typing import Any

from platform_shared.pii import redact_personal_ids

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_SECRET_RE = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{8,}|AKIA[0-9A-Z]{16}|eaipe_sec_[A-Za-z0-9_-]+)\b")
_SENSITIVE_KEYS = {"password", "secret", "token", "api_key", "authorization", "credential"}


def sanitize_text(value: str) -> str:
    """Scrub secret tokens, emails, SSNs, cards, and Indian IDs from telemetry text."""
    cleaned = _SECRET_RE.sub("[REDACTED_SECRET]", value)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _SSN_RE.sub("[REDACTED_SSN]", cleaned)
    cleaned, _ = redact_personal_ids(cleaned)
    return cleaned


def sanitize_attributes(attrs: dict[str, Any]) -> dict[str, Any]:
    """Recursively mask sensitive attribute keys and scrub string values."""
    sanitized: dict[str, Any] = {}
    for key, val in attrs.items():
        if key.lower() in _SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(val, str):
            sanitized[key] = sanitize_text(val)
        elif isinstance(val, dict):
            sanitized[key] = sanitize_attributes(val)
        else:
            sanitized[key] = val
    return sanitized
