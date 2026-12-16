#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PHASES=(
  "01-api-gateway-ingress"
  "02-compute-runtime"
  "03-workflow-orchestration"
  "04-state-agent-memory"
  "05-messaging-events"
  "06-caching-performance"
  "07-data-ingestion-rag"
  "08-model-inference-routing"
  "09-agent-runtime-tools"
  "10-security-governance"
  "11-observability-agentops"
  "12-reliability-disaster-recovery"
  "13-finops"
  "14-platform-integration"
  "15-ai-sdlc-integration"
  "16-e2e-failure-resilience"
  "17-production-readiness-review"
)

REQUIRED_DOCS=(
  "problem-statement.md"
  "architecture.md"
  "design-decisions.md"
  "edge-cases.md"
  "failover-strategy.md"
  "recovery-runbook.md"
  "cost-analysis.md"
  "lessons-learned.md"
)

REQUIRED_DIRS=(
  "src/application"
  "src/handlers"
  "src/config"
  "infrastructure/terraform"
  "infrastructure/localstack"
  "tests/unit"
  "tests/integration"
  "tests/negative"
  "tests/edge_cases"
  "tests/failure_injection"
  "tests/failover"
  "tests/recovery"
  "tests/performance"
  "tests/security"
  "fixtures/valid"
  "fixtures/invalid"
  "fixtures/synthetic"
  "scripts"
  "reports"
)

REQUIRED_SCRIPTS=("setup.sh" "deploy.sh" "validate.sh" "destroy.sh")
REQUIRED_REPORTS=("test-results.md" "failure-analysis.md" "phase-assessment.md")

errors=0

for phase in "${PHASES[@]}"; do
  phase_dir="${ROOT_DIR}/phases/${phase}"
  if [[ ! -f "${phase_dir}/README.md" ]]; then
    echo "MISSING: ${phase}/README.md"
    errors=$((errors + 1))
  fi
  for doc in "${REQUIRED_DOCS[@]}"; do
    if [[ ! -f "${phase_dir}/docs/${doc}" ]]; then
      echo "MISSING: ${phase}/docs/${doc}"
      errors=$((errors + 1))
    fi
  done
  for dir in "${REQUIRED_DIRS[@]}"; do
    if [[ ! -d "${phase_dir}/${dir}" ]]; then
      echo "MISSING DIR: ${phase}/${dir}"
      errors=$((errors + 1))
    fi
  done
  for script in "${REQUIRED_SCRIPTS[@]}"; do
    if [[ ! -x "${phase_dir}/scripts/${script}" ]]; then
      echo "MISSING OR NOT EXECUTABLE: ${phase}/scripts/${script}"
      errors=$((errors + 1))
    fi
  done
  for report in "${REQUIRED_REPORTS[@]}"; do
    if [[ ! -f "${phase_dir}/reports/${report}" ]]; then
      echo "MISSING: ${phase}/reports/${report}"
      errors=$((errors + 1))
    fi
  done
done

if [[ "$errors" -ne 0 ]]; then
  echo "Structure validation failed with ${errors} issue(s)."
  exit 1
fi

echo "All 17 phases match the mandatory modular monorepo structure."
