# Alerts topic for AWS Budgets, Cost Anomaly Detection and CloudWatch alarms. The Landing Zone platform topic is also
# notified by the alarms (see the dashboard module). A dedicated topic is needed because the budget and anomaly services
# must be granted publish rights on the topic policy.

resource "aws_sns_topic" "cost_alerts" {
  # checkov:skip=CKV_AWS_26: AWS-managed alias/aws/sns blocks the budgets and costalerts service principals; a CMK needs a repo-owned key (docs/DECISIONS.md ADR-4). Messages carry spend figures only.
  name = "${var.name_prefix}-cost-alerts"
}

data "aws_iam_policy_document" "cost_alerts" {
  statement {
    sid       = "AllowBudgets"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.cost_alerts.arn]

    principals {
      type        = "Service"
      identifiers = ["budgets.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [var.account_id]
    }

    condition {
      test     = "ArnLike"
      variable = "aws:SourceArn"
      values   = ["arn:${var.partition}:budgets::${var.account_id}:*"]
    }
  }

  statement {
    sid       = "AllowCostAnomalyDetection"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.cost_alerts.arn]

    principals {
      type        = "Service"
      identifiers = ["costalerts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [var.account_id]
    }
  }

  statement {
    sid       = "AllowCloudWatchAlarms"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.cost_alerts.arn]

    principals {
      type        = "Service"
      identifiers = ["cloudwatch.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [var.account_id]
    }
  }
}

resource "aws_sns_topic_policy" "cost_alerts" {
  arn    = aws_sns_topic.cost_alerts.arn
  policy = data.aws_iam_policy_document.cost_alerts.json
}

resource "aws_sns_topic_subscription" "email" {
  for_each = toset(var.emails)

  topic_arn = aws_sns_topic.cost_alerts.arn
  protocol  = "email"
  endpoint  = each.value
}
