# ============================================================
# Landing Zone consumption (source of truth).
# This stack never creates VPCs, subnets, NAT, endpoints, KMS keys, the platform SNS topic, logging buckets, GuardDuty,
# Security Hub, Inspector, ECR repositories, CloudTrail, state buckets or the GitHub OIDC provider.
# Everything below is READ from the Landing Zone's remote state.
# ============================================================

variable "landing_zone_state_bucket" {
  description = "S3 bucket holding the Landing Zone Terraform state (Landing Zone output: terraform_state.bucket)."
  type        = string
}

variable "landing_zone_state_key" {
  description = "S3 key of the Landing Zone Terraform state (Landing Zone output: terraform_state.key)."
  type        = string
}

variable "landing_zone_state_region" {
  description = "Region of the Landing Zone state bucket (Landing Zone output: terraform_state.region)."
  type        = string
}

variable "expected_landing_zone_contract_version" {
  description = "Landing Zone contract_schema_version this stack was written against."
  type        = string
  default     = "3"
}

data "terraform_remote_state" "landing_zone" {
  backend = "s3"

  config = {
    bucket  = var.landing_zone_state_bucket
    key     = var.landing_zone_state_key
    region  = var.landing_zone_state_region
    encrypt = true
  }
}

data "aws_caller_identity" "current" {}

locals {

  lz = data.terraform_remote_state.landing_zone.outputs

  account_id = data.aws_caller_identity.current.account_id

  name_prefix = "${var.project_name}-${var.environment}"

  key_strategy = try(
    local.lz.Outputs.kms.key_strategy,
    "aws-managed"
  )

  reports_kms = try(
    local.lz.Outputs.kms.key.shared_keys.s3.arn,
    null
  )

  platform_topic = try(
    local.lz.Outputs.monitoring.topic_arn,
    null
  )
}

resource "terraform_data" "landing_zone_contract" {
  lifecycle {
    precondition {
      condition     = try(local.lz.Outputs.landing_zone.contract_schema_version, "") == var.expected_landing_zone_contract_version
      error_message = "The Landing Zone contract_schema_version does not match expected_landing_zone_contract_version. Review the Landing Zone changelog before applying."
    }

    precondition {
      condition     = var.primary_region == try(local.lz.Outputs.networking["af-south-1"].region, var.primary_region)
      error_message = "primary_region must equal the Landing Zone af_south_1 region."
    }
  }
}
