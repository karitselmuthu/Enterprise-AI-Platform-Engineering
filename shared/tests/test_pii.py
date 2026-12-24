"""Masking tests using published test numbers and synthetic identifiers only."""

import pytest
from platform_shared.pii import redact_personal_ids


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ("card: 4111 1111 1111 1111", "payment_card"),
        ("card 4111-1111-1111-1111.", "payment_card"),
        ("card 4111111111111111", "payment_card"),
        ("amex 378282246310005", "payment_card"),
        ("Aadhaar 2345 6789 0123", "aadhaar"),
        ("Aadhaar 2345-6789-0123", "aadhaar"),
        ("Aadhaar 234567890124", "aadhaar"),
        ("PAN ABCPE1234F", "pan"),
        ("phone +91 98765 43210", "phone"),
        ("phone +919876543210", "phone"),
        ("phone 098765-43210", "phone"),
        ("call 9876543210", "phone"),
    ],
)
def test_personal_ids_are_masked(text: str, field: str) -> None:
    masked, fields = redact_personal_ids(text)
    assert fields == [field]
    assert "[REDACTED_" in masked
    assert not any(char.isdigit() for char in masked)


@pytest.mark.parametrize(
    "text",
    [
        "Ticket INC-1042 closed in 200ms with 365 day retention",
        "Account 123456789012 in ap-south-1",
        "Order 4111111111111112 shipped",
        "Epoch 1766545694 and 1766545694795",
        "Commit 301c2d0ac162e5e40492b89d8d7cb9c7dc622851",
        "Trace 7f3e9876543210ab at 2026-12-24T01:08:14",
        "UUID 9c5b94b1-35ad-49bb-b118-8e8fc24abf80",
        "Version 2026-12-23 cost 0.000293",
    ],
)
def test_ordinary_numbers_are_kept(text: str) -> None:
    assert redact_personal_ids(text) == (text, [])


def test_multiple_ids_in_one_answer_are_all_masked() -> None:
    masked, fields = redact_personal_ids(
        "Pay 4111 1111 1111 1111, Aadhaar 2345 6789 0123, PAN ABCPE1234F, call 98765 43210"
    )
    assert fields == ["aadhaar", "pan", "payment_card", "phone"]
    assert (
        masked == "Pay [REDACTED_CARD], Aadhaar [REDACTED_AADHAAR], PAN [REDACTED_PAN], "
        "call [REDACTED_PHONE]"
    )
