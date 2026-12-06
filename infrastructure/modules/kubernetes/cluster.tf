resource "yandex_kubernetes_cluster" "this" {
  name        = "${var.name}-${var.environment}"
  description = "Managed Kubernetes cluster for credit scoring"

  network_id = var.network_id

  cluster_ipv4_range = var.cluster_ipv4_range
  service_ipv4_range = var.service_ipv4_range

  service_account_id = (
    yandex_iam_service_account.cluster.id
  )
  node_service_account_id = (
    yandex_iam_service_account.nodes.id
  )

  release_channel         = "STABLE"
  network_policy_provider = "CALICO"

  master {
    dynamic "master_location" {
      for_each = var.master_locations

      content {
        zone      = master_location.value.zone
        subnet_id = master_location.value.subnet_id
      }
    }

    public_ip = true

    security_group_ids = [
      yandex_vpc_security_group.cluster_nodes.id,
      yandex_vpc_security_group.cluster_api.id,
    ]

    maintenance_policy {
      auto_upgrade = true

      maintenance_window {
        day        = "sunday"
        start_time = "01:00"
        duration   = "3h"
      }
    }

    master_logging {
      enabled                    = true
      log_group_id               = var.log_group_id
      kube_apiserver_enabled     = true
      cluster_autoscaler_enabled = true
      events_enabled             = true
      audit_enabled              = true
    }
  }

  kms_provider {
    key_id = var.kms_key_id
  }

  workload_identity_federation {
    enabled = true
  }

  labels = local.common_labels

  depends_on = [
    yandex_resourcemanager_folder_iam_member.cluster_roles,
    yandex_resourcemanager_folder_iam_member.node_roles,
  ]
}