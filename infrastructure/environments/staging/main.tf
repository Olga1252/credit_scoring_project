locals {
  environment = "staging"

  common_labels = merge(
    var.labels,
    {
      environment = local.environment
      managed_by  = "terraform"
      project     = "credit-scoring"
    }
  )
}

module "vpc" {
  source = "../../modules/vpc"

  name        = "credit-scoring"
  environment = local.environment
  labels      = local.common_labels

  subnets = {
    primary = {
      zone           = var.zone
      v4_cidr_blocks = ["10.10.0.0/24"]
    }
  }
}

module "storage" {
  source = "../../modules/storage"

  name          = "credit-scoring"
  folder_id     = var.folder_id
  environment   = local.environment
  bucket_name   = var.artifact_bucket_name
  force_destroy = true
  labels        = local.common_labels
}

module "monitoring" {
  source = "../../modules/monitoring"

  name             = "credit-scoring"
  folder_id        = var.folder_id
  environment      = local.environment
  retention_period = "168h"
  labels           = local.common_labels
}


module "kubernetes" {
  source = "../../modules/kubernetes"

  name        = "credit-scoring"
  folder_id   = var.folder_id
  environment = local.environment

  network_id = module.vpc.network_id

  master_locations = [
    {
      zone      = var.zone
      subnet_id = module.vpc.subnet_ids["primary"]
    }
  ]

  node_zones = [var.zone]

  node_subnet_ids = [
    module.vpc.subnet_ids["primary"],
  ]

  admin_cidrs  = var.admin_cidrs
  kms_key_id   = module.storage.kms_key_id
  log_group_id = module.monitoring.log_group_id

  cpu_min_nodes     = 1
  cpu_initial_nodes = 1
  cpu_max_nodes     = 3

  enable_gpu_nodes = false

  labels = local.common_labels
}