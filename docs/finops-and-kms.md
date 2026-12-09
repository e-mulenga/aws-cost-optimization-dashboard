# FinOps and encryption

## Encryption statement

Dev/Test use AWS-managed keys. Prod uses a customer-managed key (CMK) where governance requires it, following the Landing Zone `key_strategy`.

The Landing Zone `key_strategy` is `aws-managed` and `shared_kms_keys.s3.arn` is null, so:

| Resource | Encryption |
|---|---|
| Report bucket | AWS-managed `aws/s3`, or `shared_kms_keys.s3.arn` when the Landing Zone exports one (bucket key enabled) |
| Lambda logs and environment | CloudWatch Logs default, AWS-managed `aws/lambda` |
| SNS alerts topic | Unencrypted at rest by design (ADR-4); messages carry cost figures only |
| In transit | TLS only: the bucket policy denies plain HTTP; AWS APIs use HTTPS |

IAM adds `kms:GenerateDataKey` and `kms:Decrypt` for the bucket key only when a key ARN is exported.

## Cost drivers of this stack

| Service | Billing | Guard |
|---|---|---|
| Cost Explorer API | Per paginated request | Collector makes a handful of calls per day; schedule is a variable |
| Lambda | Per invocation and duration | One daily and one weekly run, 256 MB |
| S3 | Storage and requests | Lifecycle expiry (`report_retention_days`), small JSON files |
| CloudWatch | Dashboard, custom metrics, alarms, logs | One dashboard, three alarms, bounded metric set (`top_services`), log retention |
| SNS | Per notification | Email only if subscribers are set |
| AWS Budgets, Cost Anomaly Detection | See the AWS pricing pages | One budget, one service-level monitor |

No NAT gateway, no VPC resources and no always-on compute. Check current prices on the AWS pricing pages before budgeting.

## What the stack helps you save

The waste scanner lists unattached volumes, unassociated Elastic IPs, snapshots older than `snapshot_age_days` and instances stopped longer than `stopped_instance_age_days`, in each scanned Region. It only reads; people decide what to delete.
