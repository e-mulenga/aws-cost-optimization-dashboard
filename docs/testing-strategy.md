# Testing strategy

| Layer | What | Where |
|---|---|---|
| Static | `terraform fmt -check`, `terraform validate` (no backend, no credentials) | `.github/workflows/ci.yml` |
| Policy as code | tfsec, checkov, trivy (filesystem), gitleaks, bandit | `.github/workflows/security.yml` |
| Unit: collector | Month bounds, grouping and top-N, percent of budget, day-one handling, data-unavailable handling | `tests/test_cost_collector.py` |
| Unit: scanner | Each waste rule, age thresholds, per-Region metrics | `tests/test_waste_scanner.py` |
| Unit: posture | No Landing Zone resources, approved Regions only, us-east-1 only as the billing endpoint, read-only IAM, schedules present, no account IDs | `tests/test_posture.py` |
| Scripts | `bash -n` on every script | CI |
| End to end | `scripts/invoke-collectors.sh`, then `ENV=<env> scripts/validate.sh` | per environment |
| Drills | Set a very low budget and confirm the notification arrives; deny `ce:GetCostAndUsage` and confirm the collector error alarm; stop invoking and confirm the silent alarm | quarterly |

Run locally: `python3 -I -m unittest discover -s tests`.
