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

resource "yandex_kms_symmetric_key" "artifacts" {
  name                = "${var.name}-${var.environment}-artifacts-key"
  description         = "KMS key for credit scoring artifacts"
  folder_id           = var.folder_id
  default_algorithm   = "AES_256"
  rotation_period     = "8760h"
  deletion_protection = var.environment == "production"
  labels              = local.common_labels
}

resource "yandex_storage_bucket" "artifacts" {
  bucket    = var.bucket_name
  folder_id = var.folder_id

  force_destroy         = var.force_destroy
  default_storage_class = "STANDARD"

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  versioning {
    enabled = true
  }

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        kms_master_key_id = yandex_kms_symmetric_key.artifacts.id
        sse_algorithm     = "aws:kms"
      }
    }
  }

  tags = local.common_labels
}