# 08 — Non-Functional Requirements

> **Phase:** `01-api-gateway-ingress`

| ID | Category | Proposed Target | Measurement & Validation Method |
| :--- | :--- | :--- | :--- |
| **NFR-001** | Performance | P95 gateway processing below `200 ms` under defined local load | `tests/performance/test_load.py` benchmarking 1,000 synthetic requests via ASGI `AsyncClient`/`TestClient` |
| **NFR-002** | Throughput | At least `50 req/s` under configured load profile | `tests/performance/test_load.py` measuring sustained request/second rate |
| **NFR-003** | Security | Zero unauthorized requests reaching the mock backend | `tests/security/test_access_control.py` asserting backend call count stays `0` on `401`/`403`/`429`/`400`/`422` |
| **NFR-004** | Observability | 100% request correlation across headers, payloads, and logs | `tests/integration/test_api.py` verifying `X-Correlation-ID` on every response and log record |
| **NFR-005** | Reliability | Controlled response (`503`/`504`) for every simulated backend failure | `tests/failure_injection/` simulating `FI-001`..`FI-012` |
| **NFR-006** | Recovery | Automatic recovery after throttling window resets | `tests/recovery/test_rate_limit_recovery.py` verifying traffic resumes after window expiration |
| **NFR-007** | Privacy | Zero credentials, JWT tokens, or sensitive payload fields in logs | `tests/security/test_access_control.py` inspecting captured JSON logs |
| **NFR-008** | Cost | Document local resource consumption and estimated AWS cost | `docs/27-cost-analysis.md` and `docs/cost-analysis.md` |
| **NFR-009** | Maintainability | Configurable limits without application code changes | `config/gateway.yaml`, `config/performance-targets.yaml`, and env overrides tested in `tests/unit/` |
