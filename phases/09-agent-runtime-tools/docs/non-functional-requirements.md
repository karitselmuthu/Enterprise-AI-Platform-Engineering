# Non-Functional Requirements — Phase 09

| ID | Category | Target | Validation |
| :--- | :--- | :--- | :--- |
| `NFR-001` | Loop Bounds | Zero runs exceed `max_steps` (`6`) or `max_tool_calls` (`5`) | Edge-case & loop-limit tests |
| `NFR-002` | Tool Safety | `100%` of high-risk tools require explicit operator approval | Integration & security suites |
| `NFR-003` | Tool Timeout | Tool exceeding `tool_timeout_seconds` halts deterministically | Failure injection suite |
| `NFR-004` | Restart / Resume | Interrupted or paused runs resume without re-running completed tool calls | Recovery tests |
| `NFR-005` | Performance | Synthetic 2-tool agent run completes `< 50 ms` P95 locally | Performance test |
