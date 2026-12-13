output "log_group_id" {
  description = "Centralized Cloud Logging group ID"
  value       = yandex_logging_group.this.id
}

output "dashboard_id" {
  description = "Yandex Monitoring dashboard ID"
  value       = yandex_monitoring_dashboard.this.id
}