# Platform Roadmap

This roadmap tracks the 15 architectural layers of the Enterprise AI Platform. Each phase is developed on its own branch (`phase/<XX>-<layer-name>`), validated against the 14-point completion checklist, and merged into `main` with a release tag.

| Phase | Layer | Branch | Status | Target Tag |
| :--- | :--- | :--- | :--- | :--- |
| `01-api-gateway-ingress` | API Gateway & Ingress | `phase/01-api-gateway-ingress` | Not Started | `v0.1.0` |
| `02-compute-runtime` | Compute & Runtime | `phase/02-compute-runtime` | Not Started | `v0.2.0` |
| `03-workflow-orchestration` | Workflow Orchestration | `phase/03-workflow-orchestration` | Not Started | `v0.3.0` |
| `04-state-management` | State Management | `phase/04-state-management` | Not Started | `v0.4.0` |
| `05-messaging-events` | Messaging & Events | `phase/05-messaging-events` | Not Started | `v0.5.0` |
| `06-memory-caching` | Memory & Caching | `phase/06-memory-caching` | Not Started | `v0.6.0` |
| `07-enterprise-rag` | Enterprise RAG | `phase/07-enterprise-rag` | Not Started | `v0.7.0` |
| `08-model-inference-routing` | Model Inference & Routing | `phase/08-model-inference-routing` | Not Started | `v0.8.0` |
| `09-agent-runtime-tools` | Agent Runtime & Tools | `phase/09-agent-runtime-tools` | Not Started | `v0.9.0` |
| `10-security-governance` | Security & Governance | `phase/10-security-governance` | Not Started | `v0.10.0` |
| `11-observability-agentops` | Observability & AgentOps | `phase/11-observability-agentops` | Not Started | `v0.11.0` |
| `12-reliability-disaster-recovery` | Reliability & Disaster Recovery | `phase/12-reliability-disaster-recovery` | Not Started | `v0.12.0` |
| `13-finops` | FinOps & Cost Controls | `phase/13-finops` | Not Started | `v0.13.0` |
| `14-platform-integration` | End-to-End Platform Integration | `phase/14-platform-integration` | Not Started | `v0.14.0` |
| `15-ai-sdlc-integration` | AI SDLC Integration | `phase/15-ai-sdlc-integration` | Not Started | `v0.15.0` |

## Phase Execution Rules

1. **Isolate dependencies**: Spin up only the containers and LocalStack services needed for the active phase (8 GB RAM constraint).
2. **Test failure modes**: Every phase requires negative tests, edge-case tests, failure injection, failover, and recovery verification.
3. **Clean up infrastructure**: Run `./scripts/destroy.sh` and verify zero orphaned cloud or local resources before marking a phase complete.
4. **Consolidate evidence**: Record outcomes in `phases/<phase>/reports/` and roll up summaries into `reports/`.
