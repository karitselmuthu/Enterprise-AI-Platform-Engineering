"""Unit tests for route and category authorization."""

import pytest
from handlers.authentication import AuthContext
from handlers.authorization import Authorizer
from handlers.error_handler import AuthorizationError


@pytest.mark.unit
def test_route_authorization_allows_matching_scope_or_admin(gateway_settings) -> None:
    authz = Authorizer(gateway_settings)
    analyst = AuthContext("u1", "acme-fin", "analyst", ("requests:submit",), {})
    admin = AuthContext("admin-1", "acme-plat", "admin", (), {})

    authz.authorize_route("POST /api/v1/requests", analyst)
    authz.authorize_route("GET /metrics", admin)


@pytest.mark.unit
def test_route_authorization_denies_missing_scope(gateway_settings) -> None:
    authz = Authorizer(gateway_settings)
    reader = AuthContext("u1", "acme-fin", "analyst", ("requests:read",), {})
    with pytest.raises(AuthorizationError):
        authz.authorize_route("POST /api/v1/requests", reader)
    with pytest.raises(AuthorizationError):
        authz.authorize_route("GET /metrics", reader)


@pytest.mark.unit
def test_category_authorization_and_tenant_boundary(gateway_settings) -> None:
    authz = Authorizer(gateway_settings)
    analyst = AuthContext("u1", "acme-fin", "analyst", ("requests:submit",), {})
    authz.authorize_request("knowledge-query", "acme-fin", analyst)

    with pytest.raises(AuthorizationError):
        authz.authorize_request("deployment-approval", "acme-fin", analyst)

    with pytest.raises(AuthorizationError):
        authz.authorize_request("knowledge-query", "acme-other", analyst)
