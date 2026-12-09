# 💰 AWS Cost Optimization Dashboard

[![AWS](https://img.shields.io/badge/AWS-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com)
[![Terraform](https://img.shields.io/badge/Terraform-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)](https://terraform.io)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

> A serverless FinOps dashboard: daily cost by service, month-end forecast, budget alerts, anomaly detection and a weekly scan for idle resources. It runs in Cape Town and consumes the Landing Zone.

---

## 🎯 Business Problem Solved

| Problem | Without | With this solution |
|---|---|---|
| Overruns found after the invoice | Monthly review | Budget alerts at 80% and 100%, forecast alert |
| Unknown cost drivers | Console digging | Top services by day on one dashboard |
| Unexpected spikes | Noticed late | Cost Anomaly Detection by service |
| Forgotten resources | Paying for idle assets | Weekly list of unattached volumes, unused addresses, old snapshots, long-stopped instances |

---

## 🏗️ Architecture

![Executive view](architecture/diagrams/executive-architecture.png)

![Landing Zone integration](architecture/diagrams/landing-zone-integration.png)

![Data flow](architecture/diagrams/data-flow.png)

![Alerting flow](architecture/diagrams/alerting-flow.png)

Four more diagrams are in `architecture/diagrams/`: regional placement, IAM trust, threat model and delivery flow.

**Landing Zone:** the key strategy, S3 key slot, platform alerts topic and Region contract are consumed through remote state ([docs/landing-zone-integration.md](docs/landing-zone-integration.md)).

**Regions:** every resource runs in af-south-1. The collector calls the Cost Explorer API, which has a single endpoint in us-east-1; nothing is created there. The scanner inspects af-south-1 and eu-west-1. Sources and check date: [docs/regional-availability.md](docs/regional-availability.md).

**FinOps and encryption:** Dev/Test use AWS-managed keys. Prod uses a CMK where governance requires it, following the Landing Zone `key_strategy`. Details: [docs/finops-and-kms.md](docs/finops-and-kms.md).

---

## 📁 Project Structure

```
aws-cost-optimization-dashboard/
├── provider.tf  landing_zone.tf  main.tf  variables.tf  outputs.tf
├── modules/{storage,notifications,cost_controls,dashboard,lambda}/
├── lambda/{cost_collector,waste_scanner,shared}/
├── environments/               # common.tfvars + {dev,test,prod}/ examples
├── scripts/                    # tf.sh, invoke-collectors.sh, validate.sh, generate-diagrams.py
├── tests/                      # collector, scanner and posture tests
├── architecture/diagrams/      # 8 diagrams
├── docs/                       # ADRs, threat model, RTO/RPO, FinOps, business case
└── .github/workflows/          # ci.yml, security.yml
```

---

## 🔑 Key Components

1. **Cost collector** (daily): cost by service, month to date, forecast, budget use; metrics in the `CostOptimization` namespace and JSON reports in S3.
2. **Waste scanner** (weekly, read-only): four idle-resource checks per scanned Region.
3. **AWS Budgets**: monthly budget with actual and forecast notifications.
4. **Cost Anomaly Detection**: service-level monitor with an immediate subscription.
5. **CloudWatch dashboard and alarms**: forecast over budget, collector errors, collector silent.

---

## 🚀 Deployment Guide

Deploy the Landing Zone first.

```bash
cp environments/dev/backend.hcl.example environments/dev/backend.hcl
cp environments/dev/terraform.tfvars.example environments/dev/terraform.tfvars

scripts/tf.sh dev init
scripts/tf.sh dev plan
scripts/tf.sh dev apply

scripts/invoke-collectors.sh cost-opt-dev af-south-1   # first data
ENV=dev scripts/validate.sh
```

Requirements: Terraform >= 1.10, AWS CLI. Shared settings live in `environments/common.tfvars`. Enable your cost allocation tags in `cost_allocation_tags` (activation takes effect for new data).

---

## 🔐 Security Controls

| Control | Implementation |
|---|---|
| Least privilege | Collector: Cost Explorer reads and report writes; scanner: four EC2 Describe actions and report writes |
| Read-only by test | Posture test fails on any other action |
| Private data | Bucket with public access block, TLS-only policy, encryption |
| Alert integrity | Topic policy limited to Budgets, Cost Anomaly Detection and CloudWatch with account conditions |
| Pipeline scanning | tfsec, checkov, trivy, gitleaks, bandit |

---

## 💰 Cost

Serverless and pay-per-use: Cost Explorer API requests, two small Lambda schedules, S3, CloudWatch dashboard, metrics and alarms. No NAT gateway and no servers. Drivers and guards: [docs/finops-and-kms.md](docs/finops-and-kms.md). Check current prices on the AWS pricing pages.

---

## 📖 Documentation

[Business case](docs/BUSINESS-CASE.md) · [Issues resolved](docs/ISSUES-RESOLVED.md) · [Decisions](docs/DECISIONS.md) · [Regional availability](docs/regional-availability.md) · [Landing Zone integration](docs/landing-zone-integration.md) · [FinOps and encryption](docs/finops-and-kms.md) · [Roles](docs/rbac.md) · [Threat model](docs/threat-model.md) · [DR and RTO/RPO](docs/dr-and-resilience.md) · [Testing](docs/testing-strategy.md) · [Roadmap](docs/roadmap.md)

---

## 🧹 Teardown

```bash
scripts/tf.sh dev destroy
```

---

## 👤 Author

**Emmanuel Mulenga** — Multi-Cloud Engineer
- 🌐 [![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/emmanuel-mulenga)
- 💻 [![GitHub Profile](https://img.shields.io/badge/GitHub-e--mulenga-181717?style=flat&logo=github)](https://github.com/e-mulenga)
