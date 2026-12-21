# Step 07 — Folder Structure (`11-observability-agentops`)

```text
11-observability-agentops/
├── README.md, LOCAL_TESTING.md, Dockerfile, docker-compose.yaml, .env.example
├── config/observability-targets.yaml
├── contracts/{trace-event.json,evaluation-result.json}
├── src/
│   ├── application/{main.py,models.py,router.py,telemetry.py,evaluator.py}
│   ├── handlers/redactor.py
│   └── config/settings.py
├── infrastructure/{terraform/{main.tf,variables.tf,outputs.tf},localstack/compose.yaml}
├── fixtures/{traces,evaluations,valid,invalid,synthetic}/
├── tests/{unit,integration,evaluation,negative,edge_cases,failure_injection,failover,recovery,performance,security}/
├── scripts/
└── reports/
```
