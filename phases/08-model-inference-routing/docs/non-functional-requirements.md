# Non-Functional Requirements — Phase 08

| ID | Category | Target | Validation |
| :--- | :--- | :--- | :--- |
| `NFR-001` | Router Latency | Overhead `< 15 ms` P95 locally over mock inference | Performance test (`test_router_latency.py`) |
| `NFR-002` | Availability | Controlled fallback succeeds when primary degrades (`fallback_chain`) | Failover test (`test_provider_fallback.py`) |
| `NFR-003` | Budget Control | Zero completions allowed once tenant USD budget is exhausted | Security/negative tests (`402`) |
| `NFR-004` | Output Integrity | Malformed provider JSON rejected/retried (`502` if unrecoverable) | Failure injection suite |
| `NFR-005` | Grounding Safety | Zero hallucinated synthesis when `rag_answered=false` | `B-07` boundary & integration tests |
