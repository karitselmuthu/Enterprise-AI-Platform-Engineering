# Business Problem — Phase 08 Model Inference and Intelligent Routing

Hardcoding a single foundation model directly inside application handlers creates tight vendor lock-in, blind cost escalation, and total outages whenever that model hits throttling limits (`429`), latency spikes, or regional degradation. Enterprise AI platforms need an intelligent inference and routing control plane so callers request capabilities (`task_class`, token budget, RAG grounding) rather than brittle model endpoints:
- Simple classification or short extraction should route to low-cost, low-latency tier models (`fast-lite`), while complex analysis uses higher-capability models (`reasoning-pro`).
- Transient throttling, timeouts, malformed provider responses, or unavailable models must route safely along an approved fallback chain without crashing callers.
- Every completion must normalize tokens, model versions, latency, and estimated USD spend into deterministic usage records for downstream observability (`Phase 11`) and FinOps attribution (`Phase 13`).
