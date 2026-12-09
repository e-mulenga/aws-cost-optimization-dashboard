# Regional availability

Checked on 2026-11-26 against the AWS General Reference endpoint pages. Cape Town (af-south-1) is the primary Region. A service missing there would run from Ireland (eu-west-1) through an `ireland` provider alias. Every service this stack creates is offered in Cape Town, so no alias is defined.

| Service | af-south-1 | eu-west-1 | Used for | Source |
|---|---|---|---|---|
| AWS Lambda | Yes | Yes | Cost collector, waste scanner | https://docs.aws.amazon.com/general/latest/gr/lambda-service.html |
| Amazon EventBridge | Yes | Yes | Daily and weekly schedules | https://docs.aws.amazon.com/general/latest/gr/ev.html |
| Amazon SNS | Yes | Yes | Alerts topic | https://docs.aws.amazon.com/general/latest/gr/sns.html |
| Amazon CloudWatch | Yes | Yes | Dashboard, metrics, alarms | https://docs.aws.amazon.com/general/latest/gr/cw_region.html |
| Amazon S3 | Yes | Yes | Report bucket | https://docs.aws.amazon.com/general/latest/gr/s3.html |

## Billing services

Billing and cost services are global in scope and are not offered through a Cape Town endpoint. The General Reference billing page (https://docs.aws.amazon.com/general/latest/gr/billing.html) lists:

| API | Endpoint Region | Note |
|---|---|---|
| Cost Explorer | us-east-1 only | The collector Lambda calls this endpoint |
| AWS Budgets | Listed for us-east-1, us-west-2, ca-central-1; neither approved Region is listed | The budget resource is created through the default provider and the service handles it |
| Cost Anomaly Detection | No endpoint table | Same handling as Budgets |

Consequences:

- The Terraform provider and every resource stay in af-south-1. Nothing is created in us-east-1.
- The only us-east-1 reference is the `billing_api_region` variable, validated to equal `us-east-1`, which sets the Cost Explorer client endpoint in the collector Lambda. This is an API call, not a deployment (ADR-1).
- The Lambda needs outbound HTTPS to reach that endpoint. The Landing Zone has no NAT gateway, so the functions run outside the VPC (ADR-2).
- Budgets and the anomaly subscription publish to an SNS topic in af-south-1. Neither AWS page states a Region requirement for the topic (https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-sns-policy.html, https://docs.aws.amazon.com/cost-management/latest/userguide/ad-SNS.html). Confirm the first budget notification arrives during the `scripts/validate.sh` run.

Re-check this table before adding a service.
