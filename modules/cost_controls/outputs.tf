output "budget_name" {
  value = aws_budgets_budget.monthly.name
}

output "anomaly_monitor_arn" {
  value = try(
    aws_ce_anomaly_monitor.services[0].arn,
    null
  )
}
