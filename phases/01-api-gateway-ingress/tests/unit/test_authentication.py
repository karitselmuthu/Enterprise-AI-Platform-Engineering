"""Unit tests for JWT authentication handler."""

import pytest
from handlers.authentication import JWTAuthenticator, issue_jwt
from handlers.error_handler import AuthenticationError


@pytest.mark.unit
def test_valid_jwt_returns_auth_context(gateway_settings) -> None:
    auth = JWTAuthenticator(gateway_settings)
    token = issue_jwt(
        gateway_settings,
        subject="user-01",
        tenant_id="acme-fin",
        role="analyst",
        scopes=["requests:submit"],
    )
    ctx = auth.authenticate(f"Bearer {token}")
    assert ctx.subject == "user-01"
    assert ctx.tenant_id == "acme-fin"
    assert ctx.role == "analyst"
    assert "requests:submit" in ctx.scopes


@pytest.mark.unit
@pytest.mark.parametrize(
    "header",
    [None, "", "Basic abc", "Bearer ", "Bearer not.a.jwt"],
)
def test_invalid_authorization_headers_rejected(gateway_settings, header) -> None:
    auth = JWTAuthenticator(gateway_settings)
    with pytest.raises(AuthenticationError) as exc_info:
        auth.authenticate(header)
    assert exc_info.value.status_code == 401


@pytest.mark.unit
def test_expired_jwt_rejected(gateway_settings) -> None:
    auth = JWTAuthenticator(gateway_settings)
    token = issue_jwt(
        gateway_settings,
        subject="user-01",
        tenant_id="acme-fin",
        role="analyst",
        scopes=["requests:submit"],
        expires_in_seconds=-60,
    )
    with pytest.raises(AuthenticationError) as exc_info:
        auth.authenticate(f"Bearer {token}")
    assert exc_info.value.error_code == "TOKEN_EXPIRED"


@pytest.mark.unit
def test_wrong_secret_issuer_and_audience_rejected(gateway_settings) -> None:
    auth = JWTAuthenticator(gateway_settings)
    bad_secret = issue_jwt(
        gateway_settings,
        "u",
        "t",
        "analyst",
        ["requests:submit"],
        secret="wrong-secret-0123456789",  # gitleaks:allow
    )
    bad_iss = issue_jwt(
        gateway_settings, "u", "t", "analyst", ["requests:submit"], issuer="other-issuer"
    )
    bad_aud = issue_jwt(
        gateway_settings, "u", "t", "analyst", ["requests:submit"], audience="other-audience"
    )
    for token in (bad_secret, bad_iss, bad_aud):
        with pytest.raises(AuthenticationError):
            auth.authenticate(f"Bearer {token}")


@pytest.mark.unit
def test_missing_identity_claims_rejected(gateway_settings) -> None:
    auth = JWTAuthenticator(gateway_settings)
    token = issue_jwt(gateway_settings, subject="", tenant_id="acme-fin", role="analyst", scopes=[])
    with pytest.raises(AuthenticationError):
        auth.authenticate(f"Bearer {token}")
