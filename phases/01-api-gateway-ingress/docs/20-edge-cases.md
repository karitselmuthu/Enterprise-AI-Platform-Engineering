# 20 — Edge Cases Catalogue

> **Phase:** `01-api-gateway-ingress`

| Edge Case | Expected Gateway Behavior | Verification Test |
| :--- | :--- | :--- |
| Minimum 1-char `tenant_id` / `actor_id` | Accepted (`202`) | `tests/edge_case/test_boundaries.py` |
| 64-char vs 65-char `tenant_id` | 64 accepted (`202`); 65 rejected (`422`) | `tests/edge_case/test_boundaries.py` |
| Exact `max_payload_bytes` (65,536 B) vs +1 byte | Exact accepted (`202`); +1 byte rejected (`413`) | `tests/edge_case/test_boundaries.py` |
| 100 concurrent burst calls under 60-req limit | 60 accepted (`202`), 40 throttled (`429`), backend calls = 60 | `tests/edge_case/test_concurrency.py` |
| 50 duplicate HTTP request submissions | Stateless pass-through (`202`) with 50 unique `X-Correlation-ID`s; business dedup deferred to Phase 05 | `tests/edge_case/test_duplicate_requests.py` |
| Unsafe characters in inbound `X-Correlation-ID` | Replaced with freshly minted UUIDv4 | `tests/unit/test_error_handler.py` |
