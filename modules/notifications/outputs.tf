output "topic_arn" {
  description = "Alerts topic; outputs wait for the topic policy."
  value       = aws_sns_topic.cost_alerts.arn

  depends_on = [aws_sns_topic_policy.cost_alerts]
}
