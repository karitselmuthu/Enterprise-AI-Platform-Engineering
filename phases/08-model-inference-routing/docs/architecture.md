# Architecture — Phase 08 Model Inference and Intelligent Routing

Phase 08 isolates callers from direct LLM SDK dependencies behind an intelligent model router (`port 8008`) that evaluates task-class routing policy, enforces tenant budgets and RAG grounding rules, delegates to normalized provider adapters (`MockModelProvider` locally / `BedrockProviderAdapter` on AWS), and transparently switches to approved fallbacks during throttling, timeouts, or provider outages.

![Inference Routing & Fallback Flow](diagrams/inference-routing-flow.svg)

![Inference Provider Selection & LocalStack Mapping](diagrams/inference-architecture-selection.svg)
