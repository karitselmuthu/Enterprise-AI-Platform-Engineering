"""Unit tests for VPC DNS probe Lambda handler."""

import socket
from typing import Any

import pytest
from handlers.vpc_dns_probe import lambda_handler


@pytest.mark.unit
def test_vpc_dns_probe_detects_primary_and_secondary_failover(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PRIMARY_PRIVATE_IP", "10.16.1.10")
    monkeypatch.setenv("SECONDARY_PRIVATE_IP", "10.17.1.10")

    class _DummySock:
        def __enter__(self) -> "_DummySock":
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    monkeypatch.setattr(socket, "create_connection", lambda *_a, **_kw: _DummySock())
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *_a, **_kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.16.1.10", 443))],
    )
    res_primary: dict[str, Any] = lambda_handler({"fqdn": "api.eaipe-p16.internal"})
    assert res_primary["active_region_target"] == "primary"
    assert res_primary["tcp_443_reachable"] is True

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *_a, **_kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.17.1.10", 443))],
    )
    res_secondary = lambda_handler({"fqdn": "api.eaipe-p16.internal"})
    assert res_secondary["active_region_target"] == "secondary"
    assert res_secondary["resolved_ips"] == ["10.17.1.10"]
