#!/usr/bin/env bash
# Post-apply checks. Usage: ENV=dev scripts/validate.sh        (optional: PROJECT=cost-opt REGION=af-south-1)
set -uo pipefail

ENV="${ENV:?set ENV to dev, test or prod}"
PROJECT="${PROJECT:-cost-opt}"
REGION="${REGION:-af-south-1}"
PREFIX="${PROJECT}-${ENV}"
FAILED=0

check() { # description, command...
  local desc="$1"; shift
  if "$@" >/dev/null 2>&1; then echo "[PASS] ${desc}"; else echo "[FAIL] ${desc}"; FAILED=1; fi
}

for fn in cost-collector waste-scanner; do
  check "Lambda ${PREFIX}-${fn} exists" aws lambda get-function --function-name "${PREFIX}-${fn}" --region "${REGION}"
  check "Schedule ${PREFIX}-${fn} enabled" bash -c "[ \"\$(aws events describe-rule --name ${PREFIX}-${fn} --region ${REGION} --query State --output text)\" = ENABLED ]"
done
check "Dashboard ${PREFIX}-cost exists" aws cloudwatch get-dashboard --dashboard-name "${PREFIX}-cost" --region "${REGION}"
check "Topic ${PREFIX}-cost-alerts exists" bash -c "aws sns list-topics --region ${REGION} --query 'Topics[].TopicArn' --output text | grep -q ${PREFIX}-cost-alerts"
check "Budget ${PREFIX}-monthly exists" bash -c "aws budgets describe-budget --account-id \$(aws sts get-caller-identity --query Account --output text) --budget-name ${PREFIX}-monthly"

exit "${FAILED}"
