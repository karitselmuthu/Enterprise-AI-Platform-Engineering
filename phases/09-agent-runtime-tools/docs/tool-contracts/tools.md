# Synthetic Tool Contracts — Phase 09

| Tool Name | Risk / Approval | Strict Arguments Schema | Sample Output |
| :--- | :--- | :--- | :--- |
| `lookup_ticket` | `low` / No | `ticket_id: str` matching `^INC-[0-9]{4}$` | `{"ticket_id": "INC-1042", "tier": "gold", "downtime_minutes": 45}` |
| `calculate_sla_credit` | `low` / No | `tier: "gold"\|"silver"`, `downtime_minutes: int (0..1440)` | `{"tier": "gold", "credit_percent": 10}` |
| `scale_service_replicas` | `high` / **Yes** | `service_name: str`, `replicas: int (1..10)` | `{"service_name": "inference-api", "replicas": 4, "applied": true}` |
