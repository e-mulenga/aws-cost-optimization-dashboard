variable "bucket_name" {
  type = string
}

variable "kms_key_arn" {
  type        = string
  default     = null
  description = "Landing Zone S3 key. Null uses the AWS-managed aws/s3 key."
}

variable "retention_days" {
  type = number
}
