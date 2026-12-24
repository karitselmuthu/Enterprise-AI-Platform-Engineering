"""Shared masking for payment card and Indian personal identifiers."""

import re

# Lookarounds stop a match from starting or ending inside a longer digit group.
_START = r"(?<![\w-])(?<!\d )"
_END = r"(?![\w-])(?! \d)"

_CARD_RE = re.compile(rf"{_START}\d(?:[ -]?\d){{12,18}}{_END}")
_AADHAAR_GROUPED_RE = re.compile(rf"{_START}[2-9]\d{{3}}([ -])\d{{4}}\1\d{{4}}{_END}")
_AADHAAR_PLAIN_RE = re.compile(rf"{_START}[2-9]\d{{11}}{_END}")
_PAN_RE = re.compile(r"\b[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]\b", re.IGNORECASE)
_IN_PHONE_RE = re.compile(r"(?<![\w+-])(?:(?:\+91|0091|91|0)[ -]?)?[6-9]\d{4}[ -]?\d{5}(?![\w-])")

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def _luhn_valid(digits: str) -> bool:
    total = 0
    for idx, char in enumerate(reversed(digits)):
        value = int(char)
        if idx % 2:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return total % 10 == 0


def _verhoeff_valid(digits: str) -> bool:
    check = 0
    for idx, char in enumerate(reversed(digits)):
        check = _VERHOEFF_D[check][_VERHOEFF_P[idx % 8][int(char)]]
    return check == 0


def redact_personal_ids(text: str) -> tuple[str, list[str]]:
    """Mask card, Aadhaar, PAN and Indian mobile numbers; return text and masked field names.

    Cards must pass the Luhn check. An Aadhaar written as 4-4-4 is always masked, while 12
    plain digits must pass its checksum, so most AWS account IDs and order numbers survive.
    """
    fields: list[str] = []

    def _mask(label: str, field: str, valid=None):  # noqa: ANN001, ANN202
        def _replace(match: re.Match[str]) -> str:
            digits = re.sub(r"[ -]", "", match.group(0))
            if valid is not None and not valid(digits):
                return match.group(0)
            fields.append(field)
            return f"[REDACTED_{label}]"

        return _replace

    text = _CARD_RE.sub(_mask("CARD", "payment_card", _luhn_valid), text)
    text = _AADHAAR_GROUPED_RE.sub(_mask("AADHAAR", "aadhaar"), text)
    text = _IN_PHONE_RE.sub(_mask("PHONE", "phone"), text)
    text = _AADHAAR_PLAIN_RE.sub(_mask("AADHAAR", "aadhaar", _verhoeff_valid), text)
    text = _PAN_RE.sub(_mask("PAN", "pan"), text)
    return text, sorted(set(fields))
