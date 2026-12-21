# Step 08 — Code Design (`12-reliability-disaster-recovery`)

1. `src/config/settings.py` — `ReliabilitySettings`, `PhaseSettings`, `ReliabilityConfigError`, `load_reliability_settings`.
2. `src/application/models.py` — Pydantic DR, snapshot, probe, and recovery contracts with Swagger examples.
3. `src/application/health_service.py` — Failure-domain tracking, threshold failover, and dual-region outage detection.
4. `src/application/recovery_controller.py` — SHA-256 snapshot management, corruption guards, RTO/RPO recovery & failback.
5. `src/application/router.py` & `main.py` — FastAPI API (`:8012`) and `ReliabilityContainer`.
