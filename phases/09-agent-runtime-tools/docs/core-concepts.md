# Core Concepts — Phase 09

- **Agent Loop & Stopping Conditions:** Unlike static DAG workflows, agents decide step-by-step whether to finish (`FINAL_ANSWER`), call a tool (`CALL_TOOL`), pause (`AWAITING_APPROVAL`), or halt safely (`LOOP_LIMIT_REACHED`, `TIMED_OUT`, `INTERRUPTED`).
- **Typed Tool Registry:** Every tool declares input bounds, timeout limits, and risk tier (`low` vs `high`) so unverified arguments fail validation (`422` / recorded error observation) before touching execution handlers.
- **Consequential Action Pause (`AWAITING_APPROVAL`):** Actions marked `requires_approval=true` serialize pending tool args into session state and wait safely without occupying worker threads until explicitly approved or denied.
- **Repeated-Call Circuit Breaker:** Calling the exact same `(tool_name, args)` repeatedly triggers `DUPLICATE_TOOL_CALL_LIMIT` to break stuck reasoning loops early.
