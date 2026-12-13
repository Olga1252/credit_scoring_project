output "cluster_id" {
  description = "Managed Kubernetes cluster ID"
  value       = yandex_kubernetes_cluster.this.id
}

output "cluster_name" {
  description = "Managed Kubernetes cluster name"
  value       = yandex_kubernetes_cluster.this.name
}

output "external_endpoint" {
  description = "External Kubernetes API endpoint"
  value       = yandex_kubernetes_cluster.this.master[0].external_v4_endpoint
}

output "cluster_ca_certificate" {
  description = "Kubernetes cluster CA certificate"
  value       = yandex_kubernetes_cluster.this.master[0].cluster_ca_certificate
  sensitive   = true
}

output "cpu_node_group_id" {
  description = "CPU node group ID"
  value       = yandex_kubernetes_node_group.cpu.id
}

output "gpu_node_group_id" {
  description = "Optional GPU node group ID"
  value       = try(yandex_kubernetes_node_group.gpu[0].id, null)
}

output "cluster_service_account_id" {
  description = "Cluster service account ID"
  value       = yandex_iam_service_account.cluster.id
}

output "node_service_account_id" {
  description = "Worker node service account ID"
  value       = yandex_iam_service_account.nodes.id
}

output "security_group_ids" {
  description = "Security groups created for Kubernetes"

  value = {
    cluster_nodes   = yandex_vpc_security_group.cluster_nodes.id
    cluster_api     = yandex_vpc_security_group.cluster_api.id
    node_traffic    = yandex_vpc_security_group.node_traffic.id
    public_services = yandex_vpc_security_group.public_services.id
  }
}