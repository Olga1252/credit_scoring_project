locals {
  common_labels = merge(
    var.labels,
    {
      environment = var.environment
      managed_by  = "terraform"
      project     = "credit-scoring"
    }
  )

  cluster_roles = toset([
    "k8s.clusters.agent",
    "k8s.tunnelClusters.agent",
    "vpc.publicAdmin",
    "load-balancer.admin",
    "kms.keys.encrypterDecrypter",
  ])

  node_roles = toset([
    "container-registry.images.puller",
    "logging.writer",
    "monitoring.editor",
  ])
}

resource "yandex_iam_service_account" "cluster" {
  name        = "${var.name}-${var.environment}-cluster-sa"
  description = "Service account for Kubernetes control plane"
  folder_id   = var.folder_id
}

resource "yandex_iam_service_account" "nodes" {
  name        = "${var.name}-${var.environment}-nodes-sa"
  description = "Service account for Kubernetes worker nodes"
  folder_id   = var.folder_id
}

resource "yandex_resourcemanager_folder_iam_member" "cluster_roles" {
  for_each = local.cluster_roles

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.cluster.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "node_roles" {
  for_each = local.node_roles

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.nodes.id}"
}