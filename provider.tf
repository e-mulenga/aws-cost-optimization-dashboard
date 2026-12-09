# ============================================================
# AWS Cost Optimization Dashboard: provider configuration.
# provider.tf holds the terraform{} block and every provider (no versions.tf).
# ============================================================

terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.27.0, < 7.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }

  # Partial backend: bucket and region come from environments/<env>/backend.hcl, the key from scripts/tf.sh.
  backend "s3" {}
}

# Cape Town: S3, Lambda, EventBridge, SNS and CloudWatch are all offered in af-south-1 (docs/regional-availability.md), so no
# Ireland alias is needed. Budgets, Cost Explorer and Cost Anomaly Detection are account-wide billing services with a single
# endpoint; they create no Regional resources and are reached through this provider.
provider "aws" {
  region = var.primary_region

  default_tags {
    tags = {
      Project     = "aws-cost-optimization-dashboard"
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = var.owner
      CostCenter  = var.cost_center
    }
  }
}
