# Provider Interface Contract — Phase 08

Every provider (`MockModelProvider` and `BedrockProviderAdapter`) implements:
- `invoke(model_id: str, payload: ProviderInvokeInput, spec: ModelSpec) -> ProviderRawResult`
- `is_model_available(model_id: str) -> bool`
- Standard error codes mapped cleanly by `ModelRouter`:
  - `PROVIDER_THROTTLED` (`429`) -> fallback eligible
  - `PROVIDER_TIMEOUT` (`504`) -> fallback eligible
  - `PROVIDER_UNAVAILABLE` (`503`) -> fallback eligible
  - `MALFORMED_MODEL_OUTPUT` (`502`) -> fallback eligible
