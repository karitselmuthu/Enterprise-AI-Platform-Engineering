#!/usr/bin/env python3
"""Deterministic synthetic dataset generator for Phase 01 (1,450 total records)."""

import json
from pathlib import Path

PHASE_DIR = Path(__file__).resolve().parents[1]
FIXTURES_DIR = PHASE_DIR / "fixtures"

CATEGORIES = [
    ("knowledge-query", "acme-fin", "analyst"),
    ("incident-triage", "acme-eng", "engineer"),
    ("access-request", "acme-sec", "secops"),
    ("deployment-approval", "acme-plat", "release"),
]


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(rec) for rec in records) + "\n",
        encoding="utf-8",
    )


def _write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    # 1. Valid requests (100)
    valid_records = []
    for i in range(100):
        cat, tenant, role = CATEGORIES[i % len(CATEGORIES)]
        valid_records.append(
            {
                "id": f"valid-{i:03d}",
                "role": role,
                "body": {
                    "request_id": f"req-valid-{i:03d}",
                    "tenant_id": tenant,
                    "actor_id": f"{role}-{i % 10:02d}",
                    "category": cat,
                    "payload": {"seq": i, "summary": f"Synthetic {cat} #{i}"},
                },
            }
        )
    _write_jsonl(FIXTURES_DIR / "valid" / "requests.jsonl", valid_records)

    # 2. Invalid requests (50)
    invalid_records = []
    for i in range(50):
        mode = i % 5
        if mode == 0:
            body = {
                "tenant_id": "",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
            }
            expected = 422
        elif mode == 1:
            body = {
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "bad-category",
                "payload": {},
            }
            expected = 422
        elif mode == 2:
            body = {
                "tenant_id": "acme-fin",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
                "extra": True,
            }
            expected = 422
        elif mode == 3:
            body = "{malformed-json"
            expected = 400
        else:
            body = {
                "tenant_id": "acme fin!",
                "actor_id": "u1",
                "category": "knowledge-query",
                "payload": {},
            }
            expected = 422
        invalid_records.append(
            {"id": f"invalid-{i:03d}", "expected_status": expected, "body": body}
        )
    _write_jsonl(FIXTURES_DIR / "invalid" / "requests.jsonl", invalid_records)

    # 3. Boundary requests (50)
    boundary_records = []
    for i in range(50):
        if i < 25:
            # Minimum lengths (valid 202)
            boundary_records.append(
                {
                    "id": f"boundary-min-{i:03d}",
                    "expected_status": 202,
                    "body": {
                        "request_id": f"b{i}",
                        "tenant_id": "a",
                        "actor_id": "u",
                        "category": "knowledge-query",
                        "payload": {},
                    },
                }
            )
        else:
            # Max-length tenant_id (64 chars valid vs 65 chars invalid)
            is_over = i % 2 == 1
            tenant_val = "t" * (65 if is_over else 64)
            boundary_records.append(
                {
                    "id": f"boundary-max-{i:03d}",
                    "expected_status": 422 if is_over else 202,
                    "body": {
                        "request_id": f"bmax-{i:03d}",
                        "tenant_id": tenant_val,
                        "actor_id": "u" * 64,
                        "category": "knowledge-query",
                        "payload": {"pad": "x" * 128},
                    },
                }
            )
    _write_jsonl(FIXTURES_DIR / "boundary" / "requests.jsonl", boundary_records)

    # 4. Authentication scenarios (30)
    auth_scenarios = []
    auth_modes = [
        "valid",
        "missing_header",
        "bad_scheme",
        "expired",
        "bad_signature",
        "wrong_issuer",
    ]
    for i in range(30):
        mode = auth_modes[i % len(auth_modes)]
        auth_scenarios.append(
            {
                "id": f"auth-{i:03d}",
                "mode": mode,
                "subject": f"user-{i:02d}",
                "tenant_id": "acme-fin",
                "role": "analyst",
                "expected_status": 202 if mode == "valid" else 401,
            }
        )
    _write_json(FIXTURES_DIR / "synthetic" / "users.json", auth_scenarios)

    # 5. Authorization scenarios (30)
    authz_scenarios = []
    for i in range(30):
        if i % 3 == 0:
            role, scopes, cat, tenant, expected = (
                "analyst",
                ["requests:submit"],
                "knowledge-query",
                "acme-fin",
                202,
            )
        elif i % 3 == 1:
            role, scopes, cat, tenant, expected = (
                "analyst",
                ["requests:submit"],
                "deployment-approval",
                "acme-fin",
                403,
            )
        else:
            role, scopes, cat, tenant, expected = (
                "analyst",
                ["requests:read"],
                "knowledge-query",
                "acme-fin",
                403,
            )
        authz_scenarios.append(
            {
                "id": f"authz-{i:03d}",
                "role": role,
                "scopes": scopes,
                "category": cat,
                "tenant_id": tenant,
                "expected_status": expected,
            }
        )
    _write_json(FIXTURES_DIR / "synthetic" / "roles.json", authz_scenarios)

    # 6. Failure scenarios (40)
    failure_modes = [
        ("FI-001", "backend_unavailable", 503),
        ("FI-002", "backend_timeout", 504),
        ("FI-003", "auth_provider_unavailable", 503),
        ("FI-004", "rate_limit_exceeded", 429),
        ("FI-005", "expired_token", 401),
        ("FI-006", "insufficient_permissions", 403),
        ("FI-007", "malformed_json", 400),
        ("FI-008", "oversized_payload", 413),
    ]
    failure_scenarios = []
    for i in range(40):
        fi_id, kind, status = failure_modes[i % len(failure_modes)]
        failure_scenarios.append(
            {"id": f"fail-{i:03d}", "scenario_id": fi_id, "kind": kind, "expected_status": status}
        )
    _write_json(FIXTURES_DIR / "synthetic" / "failures.json", failure_scenarios)

    # 7. Workload dataset (1,000 perf + 50 duplicate + 100 concurrent = 1,150)
    workload_records = []
    for i in range(1000):
        cat, tenant, role = CATEGORIES[i % len(CATEGORIES)]
        workload_records.append(
            {
                "id": f"perf-{i:04d}",
                "kind": "performance",
                "role": role,
                "body": {
                    "request_id": f"req-perf-{i:04d}",
                    "tenant_id": tenant,
                    "actor_id": f"load-{i % 20:02d}",
                    "category": cat,
                    "payload": {"idx": i},
                },
            }
        )
    for i in range(50):
        workload_records.append(
            {
                "id": f"dup-{i:03d}",
                "kind": "duplicate",
                "role": "analyst",
                "body": {
                    "request_id": f"req-dup-{i // 2:03d}",
                    "tenant_id": "acme-fin",
                    "actor_id": "dup-user",
                    "category": "knowledge-query",
                    "payload": {"dup_group": i // 2},
                },
            }
        )
    for i in range(100):
        workload_records.append(
            {
                "id": f"conc-{i:03d}",
                "kind": "concurrent",
                "role": "engineer",
                "body": {
                    "request_id": f"req-conc-{i:03d}",
                    "tenant_id": "acme-eng",
                    "actor_id": f"worker-{i % 10:02d}",
                    "category": "incident-triage",
                    "payload": {"worker": i % 10},
                },
            }
        )
    _write_jsonl(FIXTURES_DIR / "synthetic" / "workload.jsonl", workload_records)

    manifest = {
        "version": "1.0.0",
        "phase": "01-api-gateway-ingress",
        "counts": {
            "valid_requests": len(valid_records),
            "invalid_requests": len(invalid_records),
            "boundary_requests": len(boundary_records),
            "auth_scenarios": len(auth_scenarios),
            "authz_scenarios": len(authz_scenarios),
            "failure_scenarios": len(failure_scenarios),
            "performance_workload": 1000,
            "duplicate_requests": 50,
            "concurrent_requests": 100,
            "total": (
                len(valid_records)
                + len(invalid_records)
                + len(boundary_records)
                + len(auth_scenarios)
                + len(authz_scenarios)
                + len(failure_scenarios)
                + len(workload_records)
            ),
        },
    }
    _write_json(FIXTURES_DIR / "manifest.json", manifest)
    print(f"Generated {manifest['counts']['total']} synthetic records.")


if __name__ == "__main__":
    main()
