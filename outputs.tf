output "dashboard_name" {
  value = module.dashboard.dashboard_name
}

output "dashboard_url" {
  value = "https://${var.primary_region}.console.aws.amazon.com/cloudwatch/home?region=${var.primary_region}#dashboards:name=${module.dashboard.dashboard_name}"
}

output "report_bucket" {
  value = module.storage.bucket_name
}

output "alerts_topic_arn" {
  value = module.notifications.topic_arn
}

output "budget_name" {
  value = module.cost_controls.budget_name
}

output "function_names" {
  value = module.lambda.function_names
}

output "key_strategy" {
  description = "Landing Zone key strategy this stack followed."
  value       = local.key_strategy
}
