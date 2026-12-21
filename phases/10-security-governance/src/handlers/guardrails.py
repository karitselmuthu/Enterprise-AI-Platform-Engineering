"""Stateless input prompt screening and output PII/secret sanitization handlers."""

import re

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
_SECRET_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{8,}|AKIA[0-9A-Z]{16}|eaipe_sec_[A-Za-z0-9_-]+)\b"
)


def inspect_input(
    text: str,
    *,
    max_chars: int,
    injection_patterns: tuple[str, ...],
) -> tuple[bool, str, list[str]]:
    """Screen untrusted prompt text for length bounds and prompt-injection signatures."""
    if len(text) > max_chars:
        return False, "INPUT_TOO_LARGE", []

    normalized = " ".join(text.lower().split())
    matched = [pattern for pattern in injection_patterns if pattern in normalized]
    if matched:
        return False, "PROMPT_INJECTION_DETECTED", matched

    return True, "INPUT_SAFE", []


def sanitize_output(
    text: str,
    *,
    pii_redaction_enabled: bool = True,
) -> tuple[str, list[str]]:
    """Redact synthetic secret markers and optionally PII from model or tool output."""
    sanitized = text
    redacted: list[str] = []

    if _SECRET_TOKEN_RE.search(sanitized):
        sanitized = _SECRET_TOKEN_RE.sub("[REDACTED_SECRET]", sanitized)
        redacted.append("secret_token")

    if pii_redaction_enabled:
        if _EMAIL_RE.search(sanitized):
            sanitized = _EMAIL_RE.sub("[REDACTED_EMAIL]", sanitized)
            redacted.append("email")
        if _SSN_RE.search(sanitized):
            sanitized = _SSN_RE.sub("[REDACTED_SSN]", sanitized)
            redacted.append("ssn")
        if _PHONE_RE.search(sanitized):
            sanitized = _PHONE_RE.sub("[REDACTED_PHONE]", sanitized)
            redacted.append("phone")

    return sanitized, sorted(set(redacted))
