# Test Scenarios Catalogue — Phase 08

| ID | Category | Scenario | Expected Result | Test File |
| :--- | :--- | :--- | :--- | :--- |
| `SC-01` | Unit | Policy validation, pricing math, SSM adapter & Bedrock mock | Valid routes loaded; cost = `0.006` per 1k+1k std | `tests/unit/test_policy_cost_and_adapters.py` |
| `SC-02` | Integration | Task classes (`classification`, `rag-qa`, `reasoning`) & RAG abstention | Selects tier cleanly; `rag_answered=false` abstains at 0 cost | `tests/integration/test_routing_and_usage.py` |
| `SC-03` | Negative | Invalid `INF_*` env, bad prompt/task/model, `max_tokens` over limit | `InferenceConfigError` or HTTP `422` | `tests/negative/test_invalid_configs_and_requests.py` |
| `SC-04` | Edge Case | Token limit overflow upgrades to larger fallback; output capped | Routes `fast-lite -> balanced-std` (`MAX_TOKENS_EXCEEDED`) | `tests/edge_cases/test_token_limits_and_overrides.py` |
| `SC-05` | Failure Inj. | Throttle (`429`), timeout (`504`), unavailable (`503`), malformed (`502`) | Surfaces exact status codes when `allow_fallback=false` | `tests/failure_injection/test_provider_faults.py` |
| `SC-06` | Failover | All 4 fault modes with `allow_fallback=true` | Automatically switches to `balanced-std` (`fallback_used=true`) | `tests/failover/test_provider_fallback.py` |
| `SC-07` | Recovery | Restore `reasoning-pro` (`fault_mode="ok"`) after timeout | Subsequent `reasoning` calls return to `reasoning-pro` | `tests/recovery/test_provider_restoration.py` |
| `SC-08` | Performance | 20 multi-tier inference requests | Router + mock P95 `< 35 ms` | `tests/performance/test_router_latency.py` |
| `SC-09` | Security | Tenant budget cap (`402`) and log prompt redaction | Exhausted tenant blocked (`402`); prompt absent from logs | `tests/security/test_budget_and_log_redaction.py` |
