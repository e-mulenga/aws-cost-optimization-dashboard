# CloudWatch dashboard and alarms. Metrics are written by the collectors in Embedded Metric Format into the
# namespace var.namespace; no CloudWatch API permission is needed by the functions.

locals {
  ns = var.namespace

  widgets = [
    {
      type = "text", x = 0, y = 0, width = 24, height = 2
      properties = {
        markdown = "# Cost optimization\nDaily spend from Cost Explorer (USD, unblended), the month-end forecast against the budget, and weekly waste findings. Data is collected once a day, so use a 1-day period."
      }
    },
    {
      type = "metric", x = 0, y = 2, width = 8, height = 6
      properties = {
        title  = "Month to date vs forecast vs budget (USD)"
        view   = "singleValue"
        region = var.region
        stat   = "Maximum"
        period = 86400
        metrics = [
          [local.ns, "MonthToDateCost", { label = "Month to date" }],
          [local.ns, "ForecastMonthEndCost", { label = "Forecast month end" }],
          [local.ns, "MonthlyBudget", { label = "Budget" }]
        ]
      }
    },
    {
      type = "metric", x = 8, y = 2, width = 8, height = 6
      properties = {
        title  = "Budget use (%)"
        view   = "timeSeries"
        region = var.region
        stat   = "Maximum"
        period = 86400
        yAxis  = { left = { min = 0 } }
        annotations = {
          horizontal = [{ label = "Budget", value = 100 }]
        }
        metrics = [
          [local.ns, "BudgetUtilizationPercent", { label = "Actual" }],
          [local.ns, "ForecastBudgetPercent", { label = "Forecast" }]
        ]
      }
    },
    {
      type = "metric", x = 16, y = 2, width = 8, height = 6
      properties = {
        title  = "Collector health"
        view   = "timeSeries"
        region = var.region
        stat   = "Sum"
        period = 86400
        metrics = [
          for name in values(var.function_names) : ["AWS/Lambda", "Errors", "FunctionName", name]
        ]
      }
    },
    {
      type = "metric", x = 0, y = 8, width = 24, height = 7
      properties = {
        title   = "Daily cost by service (USD)"
        view    = "timeSeries"
        stacked = true
        region  = var.region
        period  = 86400
        stat    = "Maximum"
        metrics = [
          [{ expression = "SEARCH('{${local.ns},Service} MetricName=\"DailyCost\"', 'Maximum', 86400)", id = "e1", label = "" }]
        ]
      }
    },
    {
      type = "metric", x = 0, y = 15, width = 12, height = 6
      properties = {
        title  = "Unattached volumes and unassociated Elastic IPs"
        view   = "timeSeries"
        region = var.region
        period = 604800
        stat   = "Maximum"
        metrics = [
          [{ expression = "SEARCH('{${local.ns},Region} MetricName=\"UnattachedVolumeCount\"', 'Maximum', 604800)", id = "e2", label = "" }],
          [{ expression = "SEARCH('{${local.ns},Region} MetricName=\"UnassociatedEipCount\"', 'Maximum', 604800)", id = "e3", label = "" }]
        ]
      }
    },
    {
      type = "metric", x = 12, y = 15, width = 12, height = 6
      properties = {
        title  = "Old snapshots and long-stopped instances"
        view   = "timeSeries"
        region = var.region
        period = 604800
        stat   = "Maximum"
        metrics = [
          [{ expression = "SEARCH('{${local.ns},Region} MetricName=\"OldSnapshotCount\"', 'Maximum', 604800)", id = "e4", label = "" }],
          [{ expression = "SEARCH('{${local.ns},Region} MetricName=\"LongStoppedInstanceCount\"', 'Maximum', 604800)", id = "e5", label = "" }]
        ]
      }
    }
  ]
}

resource "aws_cloudwatch_dashboard" "cost" {
  dashboard_name = "${var.name_prefix}-cost"
  dashboard_body = jsonencode({ widgets = local.widgets })
}

resource "aws_cloudwatch_metric_alarm" "forecast_over_budget" {
  count = var.enable_alarms ? 1 : 0

  alarm_name          = "${var.name_prefix}-forecast-over-budget"
  alarm_description   = "The month-end forecast is above the monthly budget"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ForecastBudgetPercent"
  namespace           = local.ns
  period              = 86400
  statistic           = "Maximum"
  threshold           = 100
  treat_missing_data  = "notBreaching"
  alarm_actions       = compact([var.topic_arn, var.platform_topic_arn])
}

resource "aws_cloudwatch_metric_alarm" "collector_errors" {
  for_each = var.enable_alarms ? var.function_names : {}

  alarm_name          = "${var.name_prefix}-${each.key}-errors"
  alarm_description   = "The ${each.key} function returned an error"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 86400
  statistic           = "Sum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  dimensions          = { FunctionName = each.value }
  alarm_actions       = compact([var.topic_arn, var.platform_topic_arn])
}

resource "aws_cloudwatch_metric_alarm" "collector_silent" {
  count = var.enable_alarms ? 1 : 0

  alarm_name          = "${var.name_prefix}-collector-silent"
  alarm_description   = "No cost data was written for two days"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = 2
  metric_name         = "MonthlyBudget"
  namespace           = local.ns
  period              = 86400
  statistic           = "SampleCount"
  threshold           = 1
  treat_missing_data  = "breaching"
  alarm_actions       = compact([var.topic_arn, var.platform_topic_arn])
}
