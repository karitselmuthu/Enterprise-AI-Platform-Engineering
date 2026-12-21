"""Failover tests simulating fail-closed behavior when LocalStack is unreachable."""

from unittest.mock import patch

from application.main import create_security_app
from botocore.exceptions import ClientError
from config.settings import load_security_settings
from fastapi.testclient import TestClient


def test_localstack_client_error_fails_closed_safely() -> None:
    cfg = load_security_settings(env_overrides={"SEC_BACKEND_MODE": "localstack"})
    with TestClient(create_security_app(settings=cfg)) as tc:
        err = ClientError(
            {"Error": {"Code": "InternalFailure", "Message": "LocalStack unreachable"}},
            "DescribeKey",
        )
        with patch("handlers.secrets_adapter.boto3.client", side_effect=err):
            resp = tc.post(
                "/secrets/read",
                json={
                    "tenant_id": "acme-fin",
                    "actor_id": "admin-01",
                    "role": "admin",
                    "secret_name": "/eaipe/phase10/service-token",
                    "data_classification": "restricted",
                },
            )
        assert resp.status_code == 503
        assert resp.json()["detail"]["error_code"] == "SECRETS_BACKEND_UNAVAILABLE"
