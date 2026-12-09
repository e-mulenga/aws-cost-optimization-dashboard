# Architecture decision records

## ADR-1: Cost Explorer is called at its us-east-1 endpoint
Status: accepted (2026-11-26). Cost Explorer has one API endpoint (docs/regional-availability.md). The Region rule allows only af-south-1 and eu-west-1 for resources, so the stack creates nothing in us-east-1 and the collector only calls that endpoint through `billing_api_region`, a validated variable. A test fails if us-east-1 appears anywhere else. Decision for the owner: accept this API call as the single exception.

## ADR-2: Lambdas run outside the VPC
Status: accepted. The Landing Zone has no NAT gateway or interface endpoints, so VPC-attached functions could not reach Cost Explorer. The functions need no private resources and have no inbound path.

## ADR-3: AWS-managed keys by default, CMK by Landing Zone export
Status: accepted. The bucket key follows `shared_kms_keys.s3.arn` and `key_strategy`.

## ADR-4: Alerts topic without a customer key
Status: accepted. Budgets, Cost Anomaly Detection and CloudWatch publish as service principals, which cannot use `alias/aws/sns`. Messages carry cost figures only. checkov CKV_AWS_26 is skipped with this reference.

## ADR-5: No S3 access logging
Status: accepted. Landing Zone log buckets are in us-east-1, and a Region outside the approved set is not used. CloudTrail records access. checkov skips reference this record.

## ADR-6: CloudWatch dashboard, not a hosted web app
Status: accepted. A dashboard needs no servers, authentication layer or hosting cost, and uses IAM for access. Metrics use the embedded metric format.

## ADR-7: Read-only scanner
Status: accepted. The scanner reports; it never deletes, because a false positive would destroy data.

## ADR-8: Own alerts topic plus the platform topic
Status: accepted. Budgets and anomaly detection need a topic with their principals allowed, so the stack owns one. Dashboard alarms also notify the Landing Zone platform topic when exported.
