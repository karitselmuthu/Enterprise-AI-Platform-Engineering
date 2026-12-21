# Lessons Learned — Phase 09

1. **Keep Step Functions out of standalone Phase 09:** Separating Phase 03 coarse orchestration (`stepfunctions`) from Phase 09 fine-grained iterative loops kept the agent runtime fast, testable, and under `1 ms` local latency.
2. **Duplicate-call circuit breaking is essential alongside `max_steps`:** A confused model retrying identical arguments should halt on duplicate attempt `3` rather than burning remaining steps or token budget.
3. **Human-in-the-loop pauses require explicit `AWAITING_APPROVAL` persistence:** Storing `pending_action` separately from `INTERRUPTED` cleanly guarantees high-risk actions execute *only* after operator sign-off.
4. **`planner_fn` decoupling made Boundary `B-08` seamless:** Injecting Phase 08 `POST /inference/complete` directly into `create_agent_app(planner_fn=...)` verified both graceful fallback (`reasoning-pro -> balanced-std`) and total-outage (`503`) propagation without touching agent core code.
