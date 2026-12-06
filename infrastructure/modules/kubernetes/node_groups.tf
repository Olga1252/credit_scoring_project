resource "yandex_kubernetes_node_group" "cpu" {
  cluster_id  = yandex_kubernetes_cluster.this.id
  name        = "${var.name}-${var.environment}-cpu"
  description = "Autoscaled CPU node group"

  instance_template {
    platform_id = var.cpu_platform_id

    resources {
      cores         = var.cpu_cores
      memory        = var.cpu_memory
      core_fraction = 100
    }

    boot_disk {
      type = "network-ssd"
      size = 64
    }

    network_interface {
      ipv4       = true
      nat        = true
      subnet_ids = var.node_subnet_ids

      security_group_ids = [
        yandex_vpc_security_group.cluster_nodes.id,
        yandex_vpc_security_group.node_traffic.id,
        yandex_vpc_security_group.public_services.id,
      ]
    }

    scheduling_policy {
      preemptible = var.environment == "staging"
    }
  }

  allocation_policy {
    dynamic "location" {
      for_each = toset(var.node_zones)

      content {
        zone = location.value
      }
    }
  }

  scale_policy {
    auto_scale {
      min     = var.cpu_min_nodes
      initial = var.cpu_initial_nodes
      max     = var.cpu_max_nodes
    }
  }

  deploy_policy {
    max_expansion   = 1
    max_unavailable = 1
  }

  maintenance_policy {
    auto_upgrade = true
    auto_repair  = true

    maintenance_window {
      day        = "sunday"
      start_time = "04:00"
      duration   = "3h"
    }
  }

  node_labels = {
    workload    = "inference"
    accelerator = "none"
  }

  labels = local.common_labels
}

resource "yandex_kubernetes_node_group" "gpu" {
  count = var.enable_gpu_nodes ? 1 : 0

  cluster_id  = yandex_kubernetes_cluster.this.id
  name        = "${var.name}-${var.environment}-gpu"
  description = "Optional Tesla T4 GPU node group"

  instance_template {
    platform_id = var.gpu_platform_id

    resources {
      cores         = 4
      memory        = 16
      gpus          = 1
      core_fraction = 100
    }

    boot_disk {
      type = "network-ssd"
      size = 128
    }

    network_interface {
      ipv4       = true
      nat        = true
      subnet_ids = var.node_subnet_ids

      security_group_ids = [
        yandex_vpc_security_group.cluster_nodes.id,
        yandex_vpc_security_group.node_traffic.id,
      ]
    }

    scheduling_policy {
      preemptible = var.environment == "staging"
    }

    gpu_settings {
      gpu_environment = "runc_drivers_cuda"
    }
  }

  allocation_policy {
    dynamic "location" {
      for_each = toset(var.node_zones)

      content {
        zone = location.value
      }
    }
  }

  scale_policy {
    fixed_scale {
      size = 1
    }
  }

  deploy_policy {
    max_expansion   = 1
    max_unavailable = 0
  }

  maintenance_policy {
    auto_upgrade = true
    auto_repair  = true

    maintenance_window {
      day        = "sunday"
      start_time = "07:00"
      duration   = "3h"
    }
  }

  node_labels = {
    workload    = "batch-inference"
    accelerator = "nvidia-t4"
  }

  node_taints = [
    "workload=gpu:NoSchedule",
  ]

  labels = local.common_labels
}