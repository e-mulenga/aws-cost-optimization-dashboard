# Shared posture for dev, test and prod. Only identity (and the budget) differs per environment.
# Cost guards: two small Lambdas on schedules, one daily Cost Explorer query set (billed per request), 365-day report and log
# retention, no VPC resources.

primary_region     = "af-south-1"
billing_api_region = "us-east-1" # Cost Explorer has a single API endpoint; nothing is created there
scan_regions       = ["af-south-1", "eu-west-1"]

monthly_budget_usd               = 100
budget_actual_thresholds_percent = [80, 100]
anomaly_threshold_usd            = 20

collector_schedule        = "cron(0 5 * * ? *)"
scanner_schedule          = "cron(0 6 ? * MON *)"
top_services              = 8
snapshot_age_days         = 90
stopped_instance_age_days = 30

report_retention_days = 365
log_retention_days    = 365
enable_alarms         = true
