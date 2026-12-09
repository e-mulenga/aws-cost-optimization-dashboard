# Roles and permissions

| Role | Trusted by | Can | Cannot |
|---|---|---|---|
| `cost-collector` role | `lambda.amazonaws.com` | `ce:GetCostAndUsage`, `ce:GetCostForecast` (no resource-level support, so `*`); `s3:PutObject` to `reports/cost/*`; own log group; X-Ray; KMS only when a key is set | Read or change any workload resource, write elsewhere in the bucket |
| `waste-scanner` role | `lambda.amazonaws.com` | `ec2:DescribeVolumes`, `DescribeAddresses`, `DescribeSnapshots`, `DescribeInstances`; `s3:PutObject` to `reports/waste/*`; own log group; X-Ray | Delete, stop or modify anything |

Service principals: `budgets.amazonaws.com` (with `aws:SourceAccount` and `aws:SourceArn` conditions), `costalerts.amazonaws.com` and `cloudwatch.amazonaws.com` may publish to the alerts topic. EventBridge may invoke each function from its own rule only.

A test in `tests/test_posture.py` fails if a function role gains a write or delete action beyond `s3:PutObject`.
