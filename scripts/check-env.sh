#!/usr/bin/env bash
set -euo pipefail

echo "=== Local Environment Check ==="
echo "Core toolchain:"
for cmd in git python3 uv docker colima terraform; do
  if command -v "$cmd" >/dev/null 2>&1; then
    printf "  [OK] %-10s -> %s\n" "$cmd" "$(command -v "$cmd")"
  else
    printf "  [--] %-10s -> not installed\n" "$cmd"
  fi
done

echo "DevSecOps toolchain (SAST / SCA / Container / IaC):"
for cmd in semgrep gitleaks trivy checkov osv-scanner; do
  if command -v "$cmd" >/dev/null 2>&1; then
    printf "  [OK] %-12s -> %s\n" "$cmd" "$(command -v "$cmd")"
  else
    printf "  [--] %-12s -> not installed\n" "$cmd"
  fi
done

if [[ "$(uname -s)" == "Darwin" ]]; then
  total_mem_bytes=$(sysctl -n hw.memsize)
  total_mem_gb=$((total_mem_bytes / 1024 / 1024 / 1024))
  echo "  Host RAM: ${total_mem_gb} GB"
  if [[ "$total_mem_gb" -le 8 ]]; then
    echo "  Note: 8 GB RAM detected -> start only active phase services (make colima-start)."
  fi
fi
