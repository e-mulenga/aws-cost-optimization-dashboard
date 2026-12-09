# Landing Zone integration

The stack reads the Landing Zone remote state (`terraform_remote_state`) and fails the plan when `contract_schema_version` is not `"3"`.

| Landing Zone output | Used for |
|---|---|
| `contract_schema_version` | Precondition on every plan |
| `af_south_1.region` | Precondition: `primary_region` must match |
| `key_strategy` | Reported in the `key_strategy` output; documents the encryption choice |
| `shared_kms_keys.s3.arn` | Report bucket key when set; otherwise AWS-managed |
| `monitoring_topic_arn` | Added to the dashboard alarm actions beside the stack's own topic |

Never created here: VPCs, subnets, NAT, endpoints, KMS keys, the platform SNS topic, log buckets, GuardDuty, Security Hub, Inspector, ECR, CloudTrail, state buckets, the GitHub OIDC provider.

Not used: the Landing Zone VPC. The collectors call public AWS APIs and the Landing Zone has no NAT gateway or interface endpoints, so the functions run outside the VPC with no inbound path (ADR-2).

Log buckets in the Landing Zone are in us-east-1, so this stack keeps its own access trail in CloudTrail and does not enable S3 server access logging (ADR-5).
