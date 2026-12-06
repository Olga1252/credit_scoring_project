locals {
  backend_roles = toset([
    "storage.editor",
    "kms.keys.encrypterDecrypter",
  ])
}

resource "yandex_iam_service_account" "terraform_backend" {
  name        = "credit-scoring-terraform-backend"
  description = "Service account for Terraform remote state"
  folder_id   = var.folder_id
}

resource "yandex_resourcemanager_folder_iam_member" "backend_roles" {
  for_each = local.backend_roles

  folder_id = var.folder_id
  role      = each.value
  member = (
    "serviceAccount:${yandex_iam_service_account.terraform_backend.id}"
  )
}

resource "yandex_iam_service_account_static_access_key" "terraform_backend" {
  service_account_id = (
    yandex_iam_service_account.terraform_backend.id
  )
  description = "Static key for Terraform S3 backend"

  depends_on = [
    yandex_resourcemanager_folder_iam_member.backend_roles,
  ]
}

module "state_storage" {
  source = "../modules/storage"

  name          = "credit-scoring-tfstate"
  folder_id     = var.folder_id
  environment   = "production"
  bucket_name   = var.state_bucket_name
  force_destroy = false

  labels = {
    purpose = "terraform-state"
  }
}