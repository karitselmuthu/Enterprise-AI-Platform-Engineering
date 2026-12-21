# Design Decisions — Phase 09

1. **Keep Step Functions out of standalone Phase 09:** Phase 03 owns durable multi-stage orchestration (`receive -> validate -> process -> verify -> complete`); Phase 09 focuses strictly on agent loop bounds, tool schema enforcement, and approval pauses.
2. **Pause state (`AWAITING_APPROVAL`) instead of blocking threads:** Consequential actions serialize pending tool arguments and return immediately so HTTP workers never hang awaiting human review.
3. **Strict Pydantic tool input & output verification:** Prevents unvalidated model arguments (`replicas=999`, negative downtime, unknown tool names) from reaching execution handlers.
