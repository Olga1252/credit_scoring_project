output "bucket_id" {
  description = "ID of the artifacts bucket"
  value       = yandex_storage_bucket.artifacts.id
}

output "bucket_name" {
  description = "Name of the artifacts bucket"
  value       = yandex_storage_bucket.artifacts.bucket
}

output "kms_key_id" {
  description = "ID of the KMS encryption key"
  value       = yandex_kms_symmetric_key.artifacts.id
}