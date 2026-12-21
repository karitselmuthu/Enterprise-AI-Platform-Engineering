#!/usr/bin/env bash
set -euo pipefail
echo "Triggering recovery runbook against snapshot ${1:-snap-0001} on http://127.0.0.1:${DR_PORT:-8012}"
curl -fsS -X POST "http://127.0.0.1:${DR_PORT:-8012}/dr/recover" \
  -H "Content-Type: application/json" \
  -d "{\"snapshot_id\": \"${1:-snap-0001}\", \"restore_primary_health\": true}"
