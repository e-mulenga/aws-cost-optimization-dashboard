# Threat model

![Threat model](../architecture/diagrams/threat-model.png)

| # | Threat | Asset | Control | Residual |
|---|---|---|---|---|
| 1 | Cost data read by an unauthorised party | Report bucket | Private bucket, public access block, TLS-only policy, SSE, IAM only | Anyone with bucket read in the account can read reports |
| 2 | Collector abused to change resources | Workload | Read-only Describe and Cost Explorer actions, test enforcing it | Describe output reveals inventory |
| 3 | Forged alert publication | SNS topic | Topic policy limited to Budgets, Cost Anomaly Detection and CloudWatch with account conditions | Alert text is not encrypted |
| 4 | Budget overrun goes unnoticed | Spend | Actual and forecast budget notifications, anomaly subscription, forecast alarm | Billing data lags by hours |
| 5 | Collector silently stops | Visibility | Error alarm and missing-data alarm | Alarm notifies same topic |
| 6 | Secrets in the repository | Source | gitleaks in CI, `.gitignore` for backend and tfvars | Local history |
| 7 | Over-broad scan Regions | Scope | `scan_regions` validated to the approved Regions | None |
| 8 | Dependency flaw | Lambda | Only boto3 from the Lambda runtime; bandit, trivy, checkov, tfsec in CI | Runtime patching by AWS |
