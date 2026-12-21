# Step 07 — Folder Structure (`12-reliability-disaster-recovery`)

```text
12-reliability-disaster-recovery/
├── README.md, LOCAL_TESTING.md, Dockerfile, docker-compose.yaml, .env.example
├── config/reliability-targets.yaml
├── src/{application/{main.py,models.py,router.py,health_service.py,recovery_controller.py},config/settings.py,handlers/}
├── infrastructure/{terraform/{main.tf,variables.tf,outputs.tf},localstack/compose.yaml}
├── fixtures/{failures,recovery,valid,invalid,synthetic}/
├── tests/{unit,integration,negative,edge_cases,failure_injection,failover,recovery,performance,security}/
├── scripts/{setup.sh,deploy.sh,destroy.sh,validate.sh,run-local.sh,run-docker.sh,smoke-test.sh,recovery/recover-primary.sh}
└── reports/
```
