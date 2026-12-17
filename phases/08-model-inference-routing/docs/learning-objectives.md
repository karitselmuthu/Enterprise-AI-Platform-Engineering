# Learning Objectives — Phase 08

- Understand decoupling business callers from model SDK specifics using a provider-neutral adapter interface.
- Understand rule-based model routing (`task_class` + `preferred_model` + SSM weight overrides) and version pinning (`model_id@version`).
- Understand timeout handling, throttling (`429`), malformed provider output validation, and ordered fallback selection.
- Understand accurate token accounting, cost calculation, and budget exhaustion guards (`402`).
- Understand why RAG retrieval failures / empty context (`B-07`) must trigger safe model abstention instead of fabricated answers.
