# Disaster recovery and resilience

The stack holds derived data. Cost Explorer is the source of truth for spend, so lost reports and metrics can be regenerated.

| Item | RTO | RPO | Method |
|---|---|---|---|
| Whole stack (Region loss) | 4 hours | 0 (code-defined) | Apply the same code in eu-west-1 by changing `primary_region` and the Landing Zone eu_west_1 values after review; Budgets and anomaly detection are account-level |
| Report history | 4 hours | 24 hours | Bucket versioning protects against overwrite; after Region loss history is rebuilt by re-running the collector for recent days |
| Dashboard and alarms | 1 hour | 0 | `scripts/tf.sh <env> apply` |
| Failed daily run | 24 hours | 1 day | Next schedule, or `scripts/invoke-collectors.sh` |

Budget and anomaly notifications come from AWS Cost Management, not from the Lambdas, so alerts continue if the collectors fail.

Drills are listed in docs/testing-strategy.md.
