# Edge Cases — Phase 13 (`13-finops`)

- Exact threshold boundary transitions cleanly from `OK` (< 80%) to `WARNING` (>= 80% <= 100%) to `EXCEEDED` (> 100%).
- Blank whitespace tags fail with `422 MISSING_COST_TAGS` rather than accumulating under empty keys.
- Unpriced `model_id` entries reject deterministically with `400 UNKNOWN_MODEL_RATE`.
