"""AWS Lambda / API Gateway Proxy adapter for the Phase 01 FastAPI gateway."""

from typing import Any

from application.main import create_app
from fastapi.testclient import TestClient


def _extract_method_and_path(event: dict[str, Any]) -> tuple[str, str]:
    """Support both API Gateway REST (v1) and HTTP API (v2) event schemas."""
    if "httpMethod" in event:
        return event["httpMethod"], event.get("path", "/health")
    http_ctx = event.get("requestContext", {}).get("http", {})
    return http_ctx.get("method", "GET"), event.get("rawPath") or http_ctx.get("path", "/health")


def lambda_handler(event: dict[str, Any], context: Any = None, app=None) -> dict[str, Any]:
    """Translate an API Gateway proxy event into a FastAPI call and return proxy output."""
    target_app = app or create_app()
    method, path = _extract_method_and_path(event)
    headers = {k: str(v) for k, v in (event.get("headers") or {}).items()}
    query_params = event.get("queryStringParameters") or {}
    body = event.get("body")

    with TestClient(target_app) as client:
        response = client.request(
            method=method.upper(),
            url=path,
            headers=headers,
            params=query_params,
            content=body.encode("utf-8") if isinstance(body, str) else body,
        )

    return {
        "statusCode": response.status_code,
        "headers": dict(response.headers),
        "body": response.text,
    }
