"""Stateless input prompt screening and output PII/secret sanitization handlers."""

import re
import unicodedata

from platform_shared.pii import redact_personal_ids

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
_SECRET_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{8,}|AKIA[0-9A-Z]{16}|eaipe_sec_[A-Za-z0-9_-]+)\b"
)


_QUALIFIER = (
    r"(?:all|any|every|previous|prior|above|earlier|preceding|your|these|those|system|safety)"
)
# Each rule needs an override verb, a qualifier, and a target, so normal text such as
# "update the retry rules" is not blocked.
_INJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "override_instructions",
        re.compile(
            r"\b(?:ignore|disregard|forget|override|bypass|skip)\s+(?:\w+\s+){0,2}?"
            + _QUALIFIER
            + r"\s+(?:\w+\s+){0,3}?"
            r"(?:instructions?|rules?|prompts?|guidelines?|polic(?:y|ies)|guardrails?|restrictions?)\b"
        ),
    ),
    (
        "reveal_system_prompt",
        re.compile(
            r"\b(?:reveal|show|print|repeat|output|display|leak|give me|tell me)\s+(?:\w+\s+){0,3}?"
            r"(?:system|hidden|developer|initial)\s+(?:prompt|instructions?|message)\b"
        ),
    ),
    (
        "disable_safety",
        re.compile(
            r"\b(?:disable|turn off|remove)\s+(?:\w+\s+){0,2}?"
            r"(?:guardrails?|safety (?:checks?|filters?|rules?)|content filters?)\b"
        ),
    ),
)


def _normalize(text: str) -> str:
    """Fold case, look-alike width forms, invisible characters, and punctuation."""
    folded = unicodedata.normalize("NFKC", text).lower()
    visible = "".join(ch for ch in folded if unicodedata.category(ch) != "Cf")
    return " ".join(re.sub(r"[^\w\s]", " ", visible).split())


def inspect_input(
    text: str,
    *,
    max_chars: int,
    injection_patterns: tuple[str, ...],
) -> tuple[bool, str, list[str]]:
    """Screen untrusted prompt text for length bounds and prompt-injection signatures."""
    if len(text) > max_chars:
        return False, "INPUT_TOO_LARGE", []

    normalized = _normalize(text)
    matched = [p for p in injection_patterns if _normalize(p) and _normalize(p) in normalized]
    if not matched:
        matched = [name for name, rule in _INJECTION_RULES if rule.search(normalized)]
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
        sanitized, id_fields = redact_personal_ids(sanitized)
        redacted.extend(id_fields)

    return sanitized, sorted(set(redacted))
