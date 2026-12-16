# ADR-004: Progressive Deployment Strategy (Local Python -> Docker/Colima -> LocalStack -> AWS)

- **Status:** Accepted
- **Date:** 2026-12-16
- **Phase:** `01-api-gateway-ingress`

## Context
The development workstation is an 8 GB RAM Mac. Running heavy AWS emulators or clusters continuously slows iteration and causes memory pressure.

## Decision
Use a progressive four-stage environment workflow:
1. Local Python (`uv` + FastAPI) for rapid logic and automated testing,
2. Docker/Colima (`<= 256 MB` container limit) for container parity,
3. Scoped LocalStack (`apigateway,lambda,iam,logs`, `<= 1024 MB`) + Terraform for AWS resource wiring,
4. Ephemeral AWS Sandbox validated and immediately destroyed via `scripts/destroy.sh`.

## Consequences
- Positive: Fast feedback loops and controlled host RAM usage.
- Negative: Managed AWS API Gateway throttling quotas must still be verified in AWS Sandbox when scheduled.
