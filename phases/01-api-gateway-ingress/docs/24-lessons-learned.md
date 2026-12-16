# 24 — Lessons Learned

> **Phase:** `01-api-gateway-ingress`

1. **Rate limit before JSON/Pydantic parsing:** Enforcing `InMemoryRateLimiter` immediately after authn/route-authz protects CPU and memory from oversized or expensive payloads during bursts.
2. **Injectable clocks eliminate flaky tests:** Injecting a deterministic `FakeClock` into `InMemoryRateLimiter` made window-reset recovery tests (`test_rate_limit_recovery.py`) fast (`< 0.05s`) and 100% deterministic without `sleep()`.
3. **Fail-fast config catches silent misconfigurations:** Validating `jwt_secret` length, positive timeouts, and positive rate limits at startup prevents running an insecure or broken gateway.
4. **Separate `MockBackend` from model routing:** Keeping `MockBackend` behind a clean contract interface confirms Phase 01 can be thoroughly tested and broken independently before Phase 02+ exists.
