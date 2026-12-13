output "network_id" {
  description = "VPC network ID"
  value       = module.vpc.network_id
}

output "subnet_ids" {
  description = "Created subnet IDs"
  value       = module.vpc.subnet_ids
}

output "artifact_bucket_name" {
  description = "Bucket for models and datasets"
  value       = module.storage.bucket_name
}

output "kubernetes_cluster_id" {
  description = "Managed Kubernetes cluster ID"
  value       = module.kubernetes.cluster_id
}

output "kubernetes_cluster_name" {
  description = "Managed Kubernetes cluster name"
  value       = module.kubernetes.cluster_name
}

output "kubernetes_external_endpoint" {
  description = "External Kubernetes API endpoint"
  value       = module.kubernetes.external_endpoint
}

output "cpu_node_group_id" {
  description = "CPU node group ID"
  value       = module.kubernetes.cpu_node_group_id
}

output "gpu_node_group_id" {
  description = "Optional GPU node group ID"
  value       = module.kubernetes.gpu_node_group_id
}

output "log_group_id" {
  description = "Centralized Cloud Logging group ID"
  value       = module.monitoring.log_group_id
}

output "monitoring_dashboard_id" {
  description = "Yandex Monitoring dashboard ID"
  value       = module.monitoring.dashboard_id
}