"""Role, scope, and tenant authorization checks."""

from config.settings import GatewaySettings

from handlers.authentication import AuthContext
from handlers.error_handler import AuthorizationError


class Authorizer:
    """Enforce endpoint scopes, category roles, and tenant boundaries."""

    def __init__(self, settings: GatewaySettings) -> None:
        self._route_permissions = settings.route_permissions
        self._category_roles = settings.category_roles

    def authorize_route(self, route_key: str, auth: AuthContext) -> None:
        """Verify caller holds at least one required scope or admin role for the route."""
        required = self._route_permissions.get(route_key)
        if not required:
            return
        if auth.role == "admin":
            return
        if any(scope in auth.scopes for scope in required):
            return
        raise AuthorizationError(f"Missing required scope for {route_key}")

    def authorize_request(self, category: str, request_tenant_id: str, auth: AuthContext) -> None:
        """Verify caller role allows the requested category and tenant matches."""
        if auth.role != "admin" and auth.tenant_id != request_tenant_id:
            raise AuthorizationError("Cross-tenant request submission is forbidden")

        allowed_roles = self._category_roles.get(category)
        if allowed_roles is None or auth.role not in allowed_roles:
            raise AuthorizationError(f"Role '{auth.role}' is not permitted for '{category}'")
