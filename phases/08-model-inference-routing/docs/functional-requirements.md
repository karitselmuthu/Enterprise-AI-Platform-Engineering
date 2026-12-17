# Functional Requirements — Phase 08

| ID | Requirement | Endpoint / Module | Acceptance Condition |
| :--- | :--- | :--- | :--- |
| `FR-001` | Expose model registry & routing policies | `GET /models`, `routing-policy.yaml` | Lists enabled model versions, limits, pricing, and task routes |
| `FR-002` | Route completions by `task_class` or override | `POST /inference/complete` | Selects target model deterministically per policy |
| `FR-003` | Normalize completion output & token/cost usage | `InferenceService` | Records `prompt_tokens`, `completion_tokens`, `estimated_cost_usd`, `model_version` |
| `FR-004` | Execute approved fallback on provider failure | `ModelRouter` + `MockModelProvider` | Routes to next approved model on `429`/`503`/`504`/malformed when `allow_fallback=true` |
| `FR-005` | Enforce `max_tokens` and tenant USD budget | `InferenceService` | Clamps/rejects excess `max_tokens` (`422`); enforces budget (`402 BUDGET_EXHAUSTED`) |
| `FR-006` | Respect Phase 07 RAG citations & empty no-answer | `POST /inference/complete` | Preserves citations with context; returns `abstained=true` if `rag_answered=false` |
| `FR-007` | Simulate provider faults & restore models cleanly | `POST /providers/toggle` | Injects/clears `unavailable`, `throttled`, `timeout`, `malformed` per model |
| `FR-008` | Expose operational readiness & usage telemetry | `GET /health`, `/ready`, `/metrics` | Returns `503` when zero enabled models remain available |
