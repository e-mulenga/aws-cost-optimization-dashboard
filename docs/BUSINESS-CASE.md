# Business case: cloud cost optimization dashboard

## Problem
Cloud spend is reviewed after the invoice arrives. Overruns, new cost drivers and forgotten resources are found weeks late.

## Solution
A daily collector records cost by service, month to date, the month-end forecast and budget use on a CloudWatch dashboard. A budget and anomaly detection send alerts early. A weekly scanner lists idle resources in Cape Town and Ireland.

## Value

| Outcome | Measure |
|---|---|
| Early warning | Notification at 80% of budget and on forecast overrun |
| Visible drivers | Top services by day on one dashboard |
| Less waste | Count of unattached volumes, unassociated addresses, old snapshots, long-stopped instances |
| Low running cost | Serverless, no NAT, no servers |
| Consistent platform | Reuses Landing Zone keys and alerting |

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Billing data lags | Forecast and anomaly alerts, documented delay |
| Collector stops | Error and silent alarms |
| Scanner finds a resource still needed | Read-only; people decide |
