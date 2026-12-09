# ---- Identity -----------------------------------------------
variable "environment" {
  type        = string
  description = "Deployment tier: dev | test | prod."
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be one of: dev, test, prod."
  }
}

variable "project_name" {
  type    = string
  default = "cost-opt"
}

variable "owner" {
  type        = string
  description = "Team or person responsible for this stack (tag)."
}

variable "cost_center" {
  type        = string
  description = "Cost center code for billing allocation (tag)."
}

# ---- Regions ------------------------------------------------
variable "primary_region" {
  type        = string
  description = "Cape Town. Everything this stack creates runs here."
  default     = "af-south-1"
}

variable "billing_api_region" {
  type        = string
  description = "Region of the Cost Explorer API endpoint that the collector Lambda calls. Cost Explorer is offered only at us-east-1; the stack creates nothing there."
  default     = "us-east-1"
  validation {
    condition     = var.billing_api_region == "us-east-1"
    error_message = "Cost Explorer has a single API endpoint, in us-east-1."
  }
}

variable "scan_regions" {
  type        = list(string)
  description = "Regions the waste scanner inspects. Only the approved Regions are allowed."
  default     = ["af-south-1", "eu-west-1"]
  validation {
    condition     = length(var.scan_regions) > 0 && alltrue([for r in var.scan_regions : contains(["af-south-1", "eu-west-1"], r)])
    error_message = "scan_regions may contain only af-south-1 and eu-west-1."
  }
}

# ---- Budget and anomaly detection ----------------------------
variable "monthly_budget_usd" {
  type        = number
  description = "Monthly cost budget in USD (AWS Budgets limit unit)."
  default     = 100
  validation {
    condition     = var.monthly_budget_usd > 0
    error_message = "monthly_budget_usd must be greater than zero."
  }
}

variable "budget_actual_thresholds_percent" {
  type        = list(number)
  description = "Notify when actual spend passes these percentages of the budget. A forecast notification at 100 percent is always created."
  default     = [80, 100]
}

variable "anomaly_threshold_usd" {
  type        = number
  description = "Report anomalies whose total impact is at least this many USD."
  default     = 20
}

variable "notification_emails" {
  type        = list(string)
  description = "Optional email addresses subscribed to cost alerts (confirmation required)."
  default     = []
}

variable "cost_allocation_tags" {
  type        = list(string)
  description = "Tag keys to activate as cost allocation tags. A key must already appear on billed resources before it can be activated."
  default     = []
}

# ---- Collectors ---------------------------------------------
variable "collector_schedule" {
  type        = string
  description = "EventBridge schedule of the daily cost collector (UTC)."
  default     = "cron(0 5 * * ? *)"
}

variable "scanner_schedule" {
  type        = string
  description = "EventBridge schedule of the weekly waste scanner (UTC)."
  default     = "cron(0 6 ? * MON *)"
}

variable "top_services" {
  type        = number
  description = "Number of services shown individually on the daily cost chart; the rest are grouped as Other."
  default     = 8
}

variable "snapshot_age_days" {
  type        = number
  description = "Snapshots older than this are reported."
  default     = 90
}

variable "stopped_instance_age_days" {
  type        = number
  description = "Instances stopped for longer than this are reported."
  default     = 30
}

# ---- Operations ---------------------------------------------
variable "report_retention_days" {
  type    = number
  default = 365
}

variable "log_retention_days" {
  type    = number
  default = 365
}

variable "enable_alarms" {
  type    = bool
  default = true
}

variable "lambda_architecture" {
  type    = string
  default = "x86_64"
  validation {
    condition     = contains(["x86_64", "arm64"], var.lambda_architecture)
    error_message = "lambda_architecture must be x86_64 or arm64."
  }
}
