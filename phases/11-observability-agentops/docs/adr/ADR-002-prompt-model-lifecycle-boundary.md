# ADR-002: Prompt Version vs. Model Lifecycle Responsibility Boundary

- **Status:** Accepted
- **Phase:** `11-observability-agentops`

## Context

In the current 13-phase platform architecture, model catalog selection, routing policies (`routing-policy.yaml`), and budget/fallback logic live in **Phase 08 (`08-model-inference-routing`)**, while telemetry correlation, evaluation scoring, and prompt version registration (`active_prompt_versions`) live in **Phase 11 (`11-observability-agentops`)**.

## Decision

1. **Preserve strict layer separation:**
   - **Phase 08** remains the authoritative owner of model definitions, routing weights, fallback chains, and inference token caps.
   - **Phase 11** records both `prompt_version` and `model_id` on trace/eval events, validates registered prompt versions, and triggers `EvalRegressions` when output quality degrades.
2. **Defer standalone model registry / canary-shadow promotion workflows:** Do not build a separate model artifact registry or traffic-splitting proxy inside Phase 11 unless production LLMOps requirements explicitly require staged canary/shadow model promotion.

## Consequences

- Zero overlap or cyclic dependency between Phases 08 and 11; regression root-cause analysis links cleanly via correlated `(prompt_version, model_id)` pairs on every trace and evaluation result.
