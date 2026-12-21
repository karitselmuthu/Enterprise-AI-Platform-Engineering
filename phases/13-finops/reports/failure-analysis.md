# Failure Analysis — Phase 13 (`13-finops`)

- Missing mandatory allocation tags reject with `422 MISSING_COST_TAGS`.
- Unknown model pricing rejects with `400 UNKNOWN_MODEL_RATE`.
- Collector outage triggers `503 FINOPS_BACKEND_UNAVAILABLE` on writes while keeping budget evaluation reads operational.
