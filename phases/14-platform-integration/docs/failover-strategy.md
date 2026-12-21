# Failover Strategy — End-to-End Platform Integration

> **Question answered:** What happens when a composed dependency fails during Gate E execution?

| Target Layer | Injected Fault (`POST /platform/faults/toggle`) | Blast Radius & Propagation Rule | Observed Platform Outcome |
| :--- | :--- | :--- | :--- |
| **Phase `08` (Model Inference)** | `fault_active=true` disables `reasoning-pro`, `balanced-std`, and `fast-lite` (`fault_mode="unavailable"`) | Upstream steps (`01`, `10`, `03`, `02`, `04`, `05`, `06`, `07`) complete; `08` returns `503 PROVIDER_UNAVAILABLE`; `PlatformRuntime` emits an `ERROR` trace to Phase `11` and aborts before Agent (`09`) / FinOps (`13`) billing | `status="FAILED"`, `reason_code="PROVIDER_UNAVAILABLE"` (if only primary model fails, Phase `08` falls back cleanly and request finishes `COMPLETED`) |
| **Phase `10` (Security Policy Engine)** | `fault_active=true` sets `policy_outage=true` (`503`) | Fail-closed posture prevents any downstream compute, RAG, inference, or tool execution | `status="FAILED"`, `reason_code="POLICY_ENGINE_UNAVAILABLE"`, `layers_executed=["01", "10"]` |
| **Phase `11` (Telemetry Exporter)** | `fault_active=true` toggles `exporter_outage=true` | Non-blocking buffered telemetry preserves request availability; spans queue in bounded outage buffer instead of failing user requests | Request returns `COMPLETED`; `PlatformStatusResponse` shows `telemetry_metrics` buffered until exporter recovers |
| **Phase `12` (Primary Region DR)** | `fault_active=true` records two unhealthy primary region health probes | Threshold streak (`2`) fails over active DR route from `us-east-1` to `us-west-2` without halting stateless AI execution | `dr_region="us-west-2"`, `/platform/status` reports `status="degraded"`, `dr_status.active_region="us-west-2"` |
| **Phase `13` (FinOps Outage)** | `fault_active=true` enables FinOps admin outage | Graceful degradation: platform completes user answer with `total_cost_usd=0.0` rather than failing the primary user transaction | Request returns `COMPLETED` (`total_cost_usd=0.0`), flagged in FinOps outage state |
