locals {
  common_labels = merge(
    var.labels,
    {
      environment = var.environment
      managed_by  = "terraform"
      project     = "credit-scoring"
    }
  )
}

resource "yandex_logging_group" "this" {
  name             = "${var.name}-${var.environment}-logs"
  description      = "Centralized logs for the credit scoring platform"
  folder_id        = var.folder_id
  retention_period = var.retention_period
  labels           = local.common_labels
}

resource "yandex_monitoring_dashboard" "this" {
  name        = "${var.name}-${var.environment}-dashboard"
  title       = "Credit Scoring ${title(var.environment)}"
  description = "Infrastructure and application monitoring"
  folder_id   = var.folder_id
  labels      = local.common_labels

  widgets {
    title {
      text = "Credit Scoring Platform"
      size = "TITLE_SIZE_M"
    }

    position {
      x = 0
      y = 0
      w = 12
      h = 2
    }
  }

  widgets {
    text {
      text = <<-EOT
        Environment: ${var.environment}

        Application metrics are collected by Prometheus.
        Dashboards are provided by Grafana.
        Application logs are collected by Loki.
        Kubernetes audit and control-plane logs are stored
        in Yandex Cloud Logging.
      EOT
    }

    position {
      x = 0
      y = 2
      w = 12
      h = 5
    }
  }
}