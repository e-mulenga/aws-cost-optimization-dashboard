# ============================================================
# Cost optimization dashboard: collectors, budget, anomaly detection and a CloudWatch dashboard.
# Alerting and encryption choices come from the Landing Zone (landing_zone.tf).
# ============================================================

data "aws_partition" "current" {}

locals {
  metrics_namespace = "CostOptimization"
  reports_prefix    = "reports"

  reports_kms_statements = local.reports_kms == null ? [] : [{
    sid       = "ReportsKey"
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [local.reports_kms]
  }]
}

module "storage" {
  source = "./modules/storage"

  bucket_name    = "${local.name_prefix}-reports-${local.account_id}"
  kms_key_arn    = local.reports_kms
  retention_days = var.report_retention_days
}

module "notifications" {
  source = "./modules/notifications"

  name_prefix = local.name_prefix
  account_id  = local.account_id
  partition   = data.aws_partition.current.partition
  emails      = var.notification_emails
}

module "cost_controls" {
  source = "./modules/cost_controls"

  name_prefix               = local.name_prefix
  monthly_budget_usd        = var.monthly_budget_usd
  actual_thresholds_percent = var.budget_actual_thresholds_percent
  anomaly_threshold_usd     = var.anomaly_threshold_usd
  topic_arn                 = module.notifications.topic_arn
  emails                    = var.notification_emails
  cost_allocation_tags      = var.cost_allocation_tags
}

module "lambda" {
  source = "./modules/lambda"

  name_prefix        = local.name_prefix
  architecture       = var.lambda_architecture
  log_retention_days = var.log_retention_days
  enable_xray        = true

  functions = {
    cost-collector = {
      description = "Daily: yesterday's cost by service, month to date, month-end forecast and budget use."
      timeout     = 60
      memory_size = 256
      files = {
        "handler.py" = "${path.root}/lambda/cost_collector/handler.py"
        "emf.py"     = "${path.root}/lambda/shared/emf.py"
      }
      environment = {
        METRICS_NAMESPACE  = local.metrics_namespace
        REPORT_BUCKET      = module.storage.bucket_name
        REPORT_PREFIX      = "${local.reports_prefix}/cost"
        MONTHLY_BUDGET_USD = tostring(var.monthly_budget_usd)
        TOP_SERVICES       = tostring(var.top_services)
        CE_ENDPOINT_REGION = var.billing_api_region
      }
      statements = concat([
        {
          # Cost Explorer actions do not support resource-level permissions.
          sid       = "ReadCost"
          actions   = ["ce:GetCostAndUsage", "ce:GetCostForecast"]
          resources = ["*"]
        },
        {
          sid       = "WriteReports"
          actions   = ["s3:PutObject"]
          resources = ["${module.storage.bucket_arn}/${local.reports_prefix}/cost/*"]
        }
      ], local.reports_kms_statements)
    }

    waste-scanner = {
      description = "Weekly: unattached volumes, unassociated Elastic IPs, old snapshots and long-stopped instances."
      timeout     = 300
      memory_size = 256
      files = {
        "handler.py" = "${path.root}/lambda/waste_scanner/handler.py"
        "emf.py"     = "${path.root}/lambda/shared/emf.py"
      }
      environment = {
        METRICS_NAMESPACE         = local.metrics_namespace
        REPORT_BUCKET             = module.storage.bucket_name
        REPORT_PREFIX             = "${local.reports_prefix}/waste"
        SCAN_REGIONS              = join(",", var.scan_regions)
        SNAPSHOT_AGE_DAYS         = tostring(var.snapshot_age_days)
        STOPPED_INSTANCE_AGE_DAYS = tostring(var.stopped_instance_age_days)
      }
      statements = concat([
        {
          # Describe actions do not support resource-level permissions.
          sid       = "DescribeCostDrivers"
          actions   = ["ec2:DescribeVolumes", "ec2:DescribeAddresses", "ec2:DescribeSnapshots", "ec2:DescribeInstances"]
          resources = ["*"]
        },
        {
          sid       = "WriteReports"
          actions   = ["s3:PutObject"]
          resources = ["${module.storage.bucket_arn}/${local.reports_prefix}/waste/*"]
        }
      ], local.reports_kms_statements)
    }
  }
}

# ---- Schedules ----------------------------------------------
locals {
  schedules = {
    cost-collector = var.collector_schedule
    waste-scanner  = var.scanner_schedule
  }
}

resource "aws_cloudwatch_event_rule" "schedule" {
  for_each = local.schedules

  name                = "${local.name_prefix}-${each.key}"
  description         = "Runs ${each.key}"
  schedule_expression = each.value
}

resource "aws_cloudwatch_event_target" "schedule" {
  for_each = local.schedules

  rule = aws_cloudwatch_event_rule.schedule[each.key].name
  arn  = module.lambda.function_arns[each.key]
}

resource "aws_lambda_permission" "schedule" {
  for_each = local.schedules

  statement_id  = "AllowEventBridge-${each.key}"
  action        = "lambda:InvokeFunction"
  function_name = module.lambda.function_names[each.key]
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule[each.key].arn
}

module "dashboard" {
  source = "./modules/dashboard"

  name_prefix        = local.name_prefix
  namespace          = local.metrics_namespace
  region             = var.primary_region
  function_names     = module.lambda.function_names
  topic_arn          = module.notifications.topic_arn
  platform_topic_arn = local.platform_topic
  enable_alarms      = var.enable_alarms
}
