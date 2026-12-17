# ADR-002: Declarative Task-Class Routing Policy & Ordered Fallback

- **Status:** Accepted
- **Context:** Hardcoding fallback logic inside FastAPI routes makes cost optimization and model version rollouts error-prone.
- **Decision:** Drive primary selection and `fallback_chain` ordering from `config/routing-policy.yaml`, paired with explicit `allow_fallback` request control and strict `tenant_budget_limit_usd` enforcement.
- **Trade-offs:** Operators update weights, timeouts, and pricing in YAML (or SSM Parameter Store overrides) without code deployments; any unconfigured model tier is rejected fail-fast at startup.
