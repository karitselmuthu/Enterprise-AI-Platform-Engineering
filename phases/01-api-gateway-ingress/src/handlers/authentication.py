"""JWT authentication handler aligned with Amazon Cognito JWT authorizer semantics."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from config.settings import GatewaySettings
from jwt import InvalidTokenError

from handlers.error_handler import AuthenticationError


@dataclass(frozen=True)
class AuthContext:
    """Verified caller identity extracted from a JWT."""

    subject: str
    tenant_id: str
    role: str
    scopes: tuple[str, ...]
    claims: dict[str, Any]


class JWTAuthenticator:
    """Local HS256 JWT authenticator with simulated provider health state."""

    def __init__(self, settings: GatewaySettings) -> None:
        self._settings = settings
        self.provider_available = True

    def authenticate(self, authorization_header: str | None) -> AuthContext:
        """Verify Bearer token and return AuthContext, failing closed on errors."""
        if not self.provider_available:
            raise AuthenticationError(
                message="Authentication provider unavailable; access denied",
                error_code="AUTH_PROVIDER_UNAVAILABLE",
                status_code=503,
            )

        if not authorization_header:
            raise AuthenticationError("Missing Authorization header")

        parts = authorization_header.strip().split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
            raise AuthenticationError("Authorization header must use Bearer scheme")

        token = parts[1].strip()
        try:
            claims = jwt.decode(
                token,
                self._settings.jwt_secret,
                algorithms=[self._settings.jwt_algorithm],
                issuer=self._settings.jwt_issuer,
                audience=self._settings.jwt_audience,
                options={"require": ["sub", "exp", "iss", "aud"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationError("Authentication token has expired", "TOKEN_EXPIRED") from exc
        except InvalidTokenError as exc:
            raise AuthenticationError(f"Invalid authentication token: {exc}") from exc

        subject = str(claims.get("sub", "")).strip()
        tenant_id = str(claims.get("tenant_id", "")).strip()
        role = str(claims.get("role", "")).strip()
        raw_scopes = claims.get("scopes", [])
        if not subject or not tenant_id or not role:
            raise AuthenticationError(
                "Token missing required identity claims (sub, tenant_id, role)"
            )

        if isinstance(raw_scopes, str):
            scopes = tuple(s for s in raw_scopes.split() if s)
        elif isinstance(raw_scopes, list):
            scopes = tuple(str(s) for s in raw_scopes)
        else:
            scopes = ()

        return AuthContext(
            subject=subject,
            tenant_id=tenant_id,
            role=role,
            scopes=scopes,
            claims=claims,
        )


def issue_jwt(
    settings: GatewaySettings,
    subject: str,
    tenant_id: str,
    role: str,
    scopes: list[str] | tuple[str, ...],
    expires_in_seconds: int = 3600,
    issuer: str | None = None,
    audience: str | None = None,
    secret: str | None = None,
) -> str:
    """Issue a signed JWT for local testing and synthetic fixtures."""
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "tenant_id": tenant_id,
        "role": role,
        "scopes": list(scopes),
        "iss": issuer or settings.jwt_issuer,
        "aud": audience or settings.jwt_audience,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in_seconds)).timestamp()),
    }
    return jwt.encode(payload, secret or settings.jwt_secret, algorithm=settings.jwt_algorithm)
