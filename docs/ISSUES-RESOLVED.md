# Issues resolved while building

| # | Issue | Resolution |
|---|---|---|
| 1 | The Cost Explorer endpoint exists only in us-east-1 while only two Regions are approved | Resources stay in af-south-1; the endpoint is a validated variable and an API call only (ADR-1) |
| 2 | No NAT or endpoints in the Landing Zone, so VPC functions cannot reach billing APIs | Functions run outside the VPC (ADR-2) |
| 3 | SNS service principals cannot use the AWS-managed SNS key | Topic left unencrypted with checkov skip (ADR-4) |
| 4 | Landing Zone log buckets are in us-east-1 | No S3 access logging; CloudTrail instead (ADR-5) |
| 5 | Cost Explorer has no data on day one of a month | Collector skips month-to-date and forecast on day one |
| 6 | Cost Explorer can return DataUnavailable | Handled; the run reports and exits cleanly |
| 7 | A metric alarm on a silent collector would stay green without data | Alarm treats missing data as breaching |
