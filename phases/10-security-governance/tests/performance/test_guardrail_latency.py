"""Performance tests validating P95 policy and guardrail latency below 20 ms."""

import statistics
import time

from fastapi.testclient import TestClient


def test_guardrail_and_policy_p95_under_20ms(client: TestClient) -> None:
    latencies_ms: list[float] = []
    for idx in range(40):
        t0 = time.perf_counter()
        resp = client.post(
            "/policies/evaluate",
            json={
                "tenant_id": "acme-fin",
                "actor_id": f"analyst-{idx}",
                "role": "analyst",
                "action": "invoke_tool",
                "tool_name": "lookup_ticket",
                "data_classification": "internal",
                "prompt_text": "Check status of ticket INC-1042 for customer review.",
            },
        )
        assert resp.status_code == 200
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    p95 = statistics.quantiles(latencies_ms, n=20)[18]
    assert p95 < 20.0, f"Expected P95 < 20ms, observed {p95:.2f}ms"
