# Step 15 — Known Limitations (`11-observability-agentops`)

- Deterministic quality scoring checks length, groundedness flag, execution status, and latency SLAs locally; semantic faithfulness scoring requires an LLM-as-judge integration during AWS/production hardening.
- Bounded in-memory exporter buffers (`buffer_max_events`) drop oldest overflow events if an outage lasts longer than buffer capacity.
