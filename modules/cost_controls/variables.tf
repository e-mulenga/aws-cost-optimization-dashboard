variable "name_prefix" {
  type = string
}

variable "monthly_budget_usd" {
  type = number
}

variable "actual_thresholds_percent" {
  type = list(number)
}

variable "anomaly_threshold_usd" {
  type = number
}

variable "topic_arn" {
  type        = string
  description = "SNS topic whose policy already allows budgets and costalerts."
}

variable "emails" {
  type    = list(string)
  default = []
}

variable "cost_allocation_tags" {
  type    = list(string)
  default = []
}

variable "enable_cost_anomaly_monitor" {
  description = "Create Cost Explorer anomaly monitor."
  type        = bool
  default     = false
}

variable "existing_anomaly_monitor_arn" {
  type    = string
  default = ""
}
