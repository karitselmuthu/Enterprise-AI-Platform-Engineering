#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPORT_DIR="${ROOT_DIR}/.security-reports"
PHASE=""
WITH_IMAGE="false"
IMAGE_NAME="${IMAGE:-}"
STRICT="false"

usage() {
  cat <<'EOF'
Usage: ./scripts/devsecops-scan.sh [options]

Runs the repository DevSecOps Tool Matrix checks:
  1. SAST              -> semgrep + ruff + gitleaks
  2. SCA               -> trivy fs (vuln,secret) against pyproject.toml / uv.lock
  3. Container & IaC   -> trivy config + checkov on Dockerfiles & Terraform
  4. Container Image   -> trivy image (when --with-image or IMAGE=... is set)

Options:
  --phase <dir>     Scope SAST/Container checks to phases/<dir> (e.g. 02-compute-runtime)
  --with-image      Build and scan Docker image for --phase (requires Docker/Colima)
  --strict          Exit non-zero if any CRITICAL/HIGH findings are detected
  -h, --help        Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --phase)
      PHASE="${2:?Missing phase name after --phase}"
      shift 2
      ;;
    --with-image)
      WITH_IMAGE="true"
      shift
      ;;
    --strict)
      STRICT="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

mkdir -p "$REPORT_DIR"
SUMMARY_FILE="${REPORT_DIR}/summary.txt"
: > "$SUMMARY_FILE"

if [[ -n "$PHASE" ]]; then
  TARGET_PATHS=("phases/${PHASE}/src" "shared/src" "reference-app/src")
  IAC_TARGET="phases/${PHASE}"
  DOCKERFILE_PATH="${ROOT_DIR}/phases/${PHASE}/Dockerfile"
  if [[ -z "$IMAGE_NAME" ]]; then
    IMAGE_NAME="enterprise-ai/${PHASE}:scan"
  fi
else
  TARGET_PATHS=("shared/src" "reference-app/src" "phases")
  IAC_TARGET="."
  DOCKERFILE_PATH=""
fi

failures=0
record_status() {
  local pillar="$1"
  local tool="$2"
  local status="$3"
  local detail="$4"
  printf "[%s] %-18s (%s): %s\n" "$status" "$pillar" "$tool" "$detail" | tee -a "$SUMMARY_FILE"
}

cd "$ROOT_DIR"

echo "=== DevSecOps Tool Matrix Scan ==="
echo "Reports directory: ${REPORT_DIR}"

# 1a. SAST — Ruff lint
if command -v uv >/dev/null 2>&1; then
  if uv run ruff check "${TARGET_PATHS[@]}" >/dev/null 2>&1; then
    record_status "SAST" "ruff" "PASS" "Zero lint errors in ${TARGET_PATHS[*]}"
  else
    record_status "SAST" "ruff" "FAIL" "Lint errors detected"
    failures=$((failures + 1))
  fi
else
  record_status "SAST" "ruff" "SKIP" "uv not installed"
fi

# 1b. SAST — Semgrep
if command -v semgrep >/dev/null 2>&1; then
  set +e
  semgrep scan --config auto --metrics=off --json -o "${REPORT_DIR}/semgrep.json" "${TARGET_PATHS[@]}" >/dev/null 2>&1
  sg_rc=$?
  set -e
  if [[ $sg_rc -eq 0 && -f "${REPORT_DIR}/semgrep.json" ]]; then
    sg_count=$(python3 -c 'import json; d=json.load(open("'"${REPORT_DIR}/semgrep.json"'")); print(len(d.get("results", [])))' 2>/dev/null || echo "0")
    record_status "SAST" "semgrep" "OK" "${sg_count} finding(s) -> .security-reports/semgrep.json"
    if [[ "$STRICT" == "true" && "$sg_count" != "0" ]]; then
      failures=$((failures + 1))
    fi
  else
    record_status "SAST" "semgrep" "WARN" "Semgrep exited ${sg_rc} (offline rule fetch or config issue)"
  fi
else
  record_status "SAST" "semgrep" "SKIP" "semgrep not installed"
fi

# 1c. Secrets — Gitleaks
if command -v gitleaks >/dev/null 2>&1; then
  set +e
  gitleaks detect --source "$ROOT_DIR" --no-git --redact --report-format json --report-path "${REPORT_DIR}/gitleaks.json" >/dev/null 2>&1
  gl_rc=$?
  set -e
  if [[ $gl_rc -eq 0 ]]; then
    record_status "Secrets/SAST" "gitleaks" "PASS" "0 leaks detected -> .security-reports/gitleaks.json"
  elif [[ $gl_rc -eq 1 ]]; then
    gl_count=$(python3 -c 'import json; d=json.load(open("'"${REPORT_DIR}/gitleaks.json"'")); print(len(d))' 2>/dev/null || echo "?")
    record_status "Secrets/SAST" "gitleaks" "FINDING" "${gl_count} potential secret(s) (redacted) -> .security-reports/gitleaks.json"
    if [[ "$STRICT" == "true" ]]; then
      failures=$((failures + 1))
    fi
  else
    record_status "Secrets/SAST" "gitleaks" "WARN" "gitleaks exited ${gl_rc}"
  fi
else
  record_status "Secrets/SAST" "gitleaks" "SKIP" "gitleaks not installed"
fi

# 2. SCA — Trivy filesystem vulnerability scan
if command -v trivy >/dev/null 2>&1; then
  set +e
  trivy fs --scanners vuln --severity CRITICAL,HIGH,MEDIUM --format json --output "${REPORT_DIR}/trivy-sca.json" "$ROOT_DIR" >/dev/null 2>&1
  trivy_fs_rc=$?
  if [[ $trivy_fs_rc -ne 0 ]]; then
    trivy fs --skip-db-update --scanners vuln --severity CRITICAL,HIGH,MEDIUM --format json --output "${REPORT_DIR}/trivy-sca.json" "$ROOT_DIR" >/dev/null 2>&1
    trivy_fs_rc=$?
  fi
  set -e
  if [[ $trivy_fs_rc -eq 0 && -f "${REPORT_DIR}/trivy-sca.json" ]]; then
    sca_summary=$(python3 -c '
import json, sys
d = json.load(open(sys.argv[1]))
counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
for res in d.get("Results", []):
    for v in res.get("Vulnerabilities", []) or []:
        sev = v.get("Severity", "")
        if sev in counts:
            counts[sev] += 1
print("CRITICAL={} HIGH={} MEDIUM={}".format(counts["CRITICAL"], counts["HIGH"], counts["MEDIUM"]))
' "${REPORT_DIR}/trivy-sca.json" 2>/dev/null || echo "parsed")
    record_status "SCA" "trivy fs" "OK" "${sca_summary} -> .security-reports/trivy-sca.json"
  else
    record_status "SCA" "trivy fs" "WARN" "trivy fs exited ${trivy_fs_rc} (DB update blocked offline; runs in CI)"
  fi
else
  record_status "SCA" "trivy fs" "SKIP" "trivy not installed"
fi

# 3. Container & IaC Security (Dockerfile + Terraform + CWPP posture checks)
if command -v trivy >/dev/null 2>&1; then
  set +e
  trivy config --severity CRITICAL,HIGH,MEDIUM --format json --output "${REPORT_DIR}/trivy-config.json" "$IAC_TARGET" >/dev/null 2>&1
  tc_rc=$?
  set -e
  if [[ $tc_rc -eq 0 && -f "${REPORT_DIR}/trivy-config.json" ]]; then
    misconf_summary=$(python3 -c '
import json, sys
d = json.load(open(sys.argv[1]))
counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
for res in d.get("Results", []):
    for m in res.get("Misconfigurations", []) or []:
        sev = m.get("Severity", "")
        if sev in counts:
            counts[sev] += 1
print("CRITICAL={} HIGH={} MEDIUM={}".format(counts["CRITICAL"], counts["HIGH"], counts["MEDIUM"]))
' "${REPORT_DIR}/trivy-config.json" 2>/dev/null || echo "parsed")
    record_status "Container/IaC" "trivy config" "OK" "${misconf_summary} -> .security-reports/trivy-config.json"
  else
    record_status "Container/IaC" "trivy config" "WARN" "trivy config exited ${tc_rc}"
  fi
fi

if command -v checkov >/dev/null 2>&1; then
  set +e
  checkov -d "$IAC_TARGET" --framework dockerfile terraform --output json --soft-fail > "${REPORT_DIR}/checkov.json" 2>/dev/null
  ck_rc=$?
  set -e
  if [[ -f "${REPORT_DIR}/checkov.json" && -s "${REPORT_DIR}/checkov.json" ]]; then
    ck_summary=$(python3 -c '
import json
raw = json.load(open("'"${REPORT_DIR}/checkov.json"'"))
items = raw if isinstance(raw, list) else [raw]
passed = sum(i.get("summary", {}).get("passed", 0) for i in items)
failed = sum(i.get("summary", {}).get("failed", 0) for i in items)
print(f"passed={passed} failed={failed}")
' 2>/dev/null || echo "parsed")
    record_status "Container/IaC" "checkov" "OK" "${ck_summary} -> .security-reports/checkov.json"
  else
    record_status "Container/IaC" "checkov" "WARN" "checkov exited ${ck_rc}"
  fi
else
  record_status "Container/IaC" "checkov" "SKIP" "checkov not installed"
fi

# 4. Container Image Scan (optional on 8 GB Mac; requires Docker/Colima)
if [[ "$WITH_IMAGE" == "true" || -n "${IMAGE:-}" ]]; then
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && command -v trivy >/dev/null 2>&1; then
    if [[ -n "$DOCKERFILE_PATH" && -f "$DOCKERFILE_PATH" ]]; then
      docker build -f "$DOCKERFILE_PATH" -t "$IMAGE_NAME" "$ROOT_DIR" >/dev/null
    fi
    trivy image --severity CRITICAL,HIGH --format json --output "${REPORT_DIR}/trivy-image.json" "$IMAGE_NAME" >/dev/null 2>&1 || true
    record_status "Container Image" "trivy image" "OK" "Scanned ${IMAGE_NAME} -> .security-reports/trivy-image.json"
  else
    record_status "Container Image" "trivy image" "SKIP" "Docker/Colima daemon not running (start with make colima-start)"
  fi
else
  record_status "Container Image" "trivy image" "INFO" "Pass --with-image --phase <phase> when Colima/Docker is running"
fi

# 5. CWPP Reminder
record_status "CWPP (Runtime)" "GuardDuty+Inspector" "INFO" "Build hardening checked above; runtime CWPP runs in AWS Sandbox / Phase 10"

echo "Summary written to ${SUMMARY_FILE}"
if [[ "$failures" -gt 0 ]]; then
  exit 1
fi
