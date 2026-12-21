# Step 07 — Folder Structure (`13-finops`)

```text
13-finops/
├── README.md, LOCAL_TESTING.md, Dockerfile, docker-compose.yaml, .env.example
├── config/finops-targets.yaml
├── contracts/cost-record.json
├── src/{application/{main.py,models.py,router.py,cost_service.py,budget_evaluator.py},config/settings.py,handlers/}
├── infrastructure/{terraform/{main.tf,variables.tf,outputs.tf},localstack/compose.yaml}
├── fixtures/{usage,costs,valid,invalid,synthetic}/
├── tests/{unit,integration,negative,edge_cases,failure_injection,failover,recovery,performance,security}/
├── scripts/
└── reports/
```
