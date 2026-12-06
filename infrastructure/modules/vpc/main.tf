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

resource "yandex_vpc_network" "this" {
  name        = "${var.name}-${var.environment}"
  description = "Network for the credit scoring platform"
  labels      = local.common_labels
}

resource "yandex_vpc_subnet" "this" {
  for_each = var.subnets

  name           = "${var.name}-${var.environment}-${each.key}"
  description    = "Subnet ${each.key} for the credit scoring platform"
  zone           = each.value.zone
  network_id     = yandex_vpc_network.this.id
  v4_cidr_blocks = each.value.v4_cidr_blocks
  labels         = local.common_labels
}