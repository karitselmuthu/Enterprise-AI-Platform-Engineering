"""VPC-attached Lambda probing private DNS resolution and S3 Gateway reachability."""

import json
import os
import socket
import time
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


def lambda_handler(event: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    """Resolve private Route 53 failover hostname and check private endpoint & S3 path."""
    fqdn = event.get("fqdn") or os.environ.get("PRIVATE_API_FQDN", "api.eaipe-p16.internal")
    bucket = os.environ.get("RESILIENCE_S3_BUCKET", "")
    probe_s3 = bool(event.get("probe_s3", False))
    expected_primary_ip = os.environ.get("PRIMARY_PRIVATE_IP", "")
    expected_secondary_ip = os.environ.get("SECONDARY_PRIVATE_IP", "")

    t0 = time.perf_counter()
    resolved_ips: list[str] = []
    dns_error: str | None = None
    try:
        infos = socket.getaddrinfo(fqdn, 443, socket.AF_INET, socket.SOCK_STREAM)
        resolved_ips = sorted({info[4][0] for info in infos})
    except OSError as exc:
        dns_error = str(exc)

    tcp_reachable = False
    tcp_error: str | None = None
    if resolved_ips:
        try:
            with socket.create_connection((resolved_ips[0], 443), timeout=2.0):
                tcp_reachable = True
        except OSError as exc:
            tcp_error = str(exc)

    active_region_target = "unknown"
    if expected_primary_ip and expected_primary_ip in resolved_ips:
        active_region_target = "primary"
    elif expected_secondary_ip and expected_secondary_ip in resolved_ips:
        active_region_target = "secondary"

    s3_gateway_reachable: bool | None = None
    s3_error: str | None = None
    if probe_s3 and bucket:
        s3 = boto3.client(
            "s3",
            region_name=os.environ.get("AWS_REGION", "ap-south-1"),
            config=Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 1}),
        )
        try:
            s3.head_bucket(Bucket=bucket)
            s3_gateway_reachable = True
        except (BotoCoreError, ClientError) as exc:
            s3_gateway_reachable = False
            s3_error = str(exc)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    result = {
        "fqdn": fqdn,
        "resolved_ips": resolved_ips,
        "active_region_target": active_region_target,
        "primary_private_ip": expected_primary_ip,
        "secondary_private_ip": expected_secondary_ip,
        "tcp_443_reachable": tcp_reachable,
        "tcp_error": tcp_error,
        "dns_error": dns_error,
        "s3_gateway_reachable": s3_gateway_reachable,
        "s3_error": s3_error,
        "probe_latency_ms": elapsed_ms,
    }
    print(json.dumps(result, sort_keys=True))
    return result
