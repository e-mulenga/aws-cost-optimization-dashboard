#!/usr/bin/env bash
# Runs both collectors once so the dashboard has data before the first schedule fires.
# Usage: scripts/invoke-collectors.sh <name_prefix> [region]     e.g. cost-opt-dev af-south-1
set -euo pipefail

PREFIX="${1:?name prefix required (project_name-environment, for example cost-opt-dev)}"
REGION="${2:-af-south-1}"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

for fn in cost-collector waste-scanner; do
  echo "Invoking ${PREFIX}-${fn} in ${REGION}"
  aws lambda invoke --function-name "${PREFIX}-${fn}" --region "${REGION}" \
    --cli-binary-format raw-in-base64-out --payload '{}' "${TMP}/${fn}.json" >/dev/null
  cat "${TMP}/${fn}.json"
  echo
done
