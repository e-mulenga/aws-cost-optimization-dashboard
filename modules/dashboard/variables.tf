variable "name_prefix" {
  type = string
}

variable "namespace" {
  type = string
}

variable "region" {
  type = string
}

variable "function_names" {
  type        = map(string)
  description = "Collector function names by short name."
}

variable "topic_arn" {
  type = string
}

variable "platform_topic_arn" {
  type        = string
  default     = null
  description = "Landing Zone platform alerts topic (same Region as the alarms)."
}

variable "enable_alarms" {
  type    = bool
  default = true
}
