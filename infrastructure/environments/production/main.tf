locals {
  environment = "production"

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
    zone-a = {
      zone           = "ru-central1-a"
      v4_cidr_blocks = ["10.20.0.0/24"]
    }

    zone-b = {
      zone           = "ru-central1-b"
      v4_cidr_blocks = ["10.21.0.0/24"]
    }

    zone-d = {
      zone           = "ru-central1-d"
      v4_cidr_blocks = ["10.22.0.0/24"]
    }
  }
}

module "storage" {
  source = "../../modules/storage"

  name          = "credit-scoring"
  folder_id     = var.folder_id
  environment   = local.environment
  bucket_name   = var.artifact_bucket_name
  force_destroy = false
  labels        = local.common_labels
}

module "monitoring" {
  source = "../../modules/monitoring"

  name             = "credit-scoring"
  folder_id        = var.folder_id
  environment      = local.environment
  retention_period = "720h"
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
      zone      = "ru-central1-a"
      subnet_id = module.vpc.subnet_ids["zone-a"]
    },
    {
      zone      = "ru-central1-b"
      subnet_id = module.vpc.subnet_ids["zone-b"]
    },
    {
      zone      = "ru-central1-d"
      subnet_id = module.vpc.subnet_ids["zone-d"]
    },
  ]

  node_zones = [
    "ru-central1-a",
    "ru-central1-b",
    "ru-central1-d",
  ]

  node_subnet_ids = [
    module.vpc.subnet_ids["zone-a"],
    module.vpc.subnet_ids["zone-b"],
    module.vpc.subnet_ids["zone-d"],
  ]

  admin_cidrs  = var.admin_cidrs
  kms_key_id   = module.storage.kms_key_id
  log_group_id = module.monitoring.log_group_id

  cpu_min_nodes     = 3
  cpu_initial_nodes = 3
  cpu_max_nodes     = 10

  enable_gpu_nodes = false

  labels = local.common_labels
}