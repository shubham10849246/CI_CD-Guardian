#!/bin/bash
set -euo pipefail

BASE="http://127.0.0.1:8000"

echo "== CI/CD Guardian Demo Runner =="

# Optional: reset flaky history for clean demo
if [ "${1:-}" == "--reset" ]; then
  echo "Resetting flaky history..."
  rm -f storage/flaky_history.json
fi

run_analyze () {
  local RUN_ID="$1"
  echo ""
  echo "---- Running analysis for $RUN_ID ----"

  local META="samples/runs/$RUN_ID/build_meta.json"
  local MAVEN="samples/runs/$RUN_ID/maven.log"
  local DOCKER="samples/runs/$RUN_ID/docker.log"
  local DEPLOY="samples/runs/$RUN_ID/deploy.log"

  # Build curl args safely (only include logs that exist)
  local args=(-s -X POST "$BASE/analyze" -F "meta=@$META")

  if [ -f "$MAVEN" ]; then args+=(-F "maven_log=@$MAVEN"); fi
  if [ -f "$DOCKER" ]; then args+=(-F "docker_log=@$DOCKER"); fi
  if [ -f "$DEPLOY" ]; then args+=(-F "deploy_log=@$DEPLOY"); fi

  # Call API and show key fields
  curl "${args[@]}" | jq '{primary_category, confidence, primary_summary, insights}'
}

run_analyze "run-001"
run_analyze "run-003"
run_analyze "run-004"
run_analyze "run-002"

echo ""
echo "---- K8s Manifest Risk Scan ----"
curl -s -X POST "$BASE/analyze" \
  -F "meta=@samples/runs/run-002/build_meta.json" \
  -F "maven_log=@samples/runs/run-002/maven.log" \
  -F "deploy_log=@samples/runs/run-002/deploy.log" \
  -F "k8s_manifest=@samples/k8s-risky.yaml" \
  | jq '.insights | {k8s_risk_score, k8s_findings}'

echo ""
echo "Demo complete ✅"
