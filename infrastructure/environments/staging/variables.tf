variable "cloud_id" {
  description = "Yandex Cloud ID"
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.cloud_id) > 0
    error_message = "cloud_id must not be empty."
  }
}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.folder_id) > 0
    error_message = "folder_id must not be empty."
  }
}

variable "zone" {
  description = "Default Yandex Cloud availability zone"
  type        = string
  default     = "ru-central1-a"
}

variable "artifact_bucket_name" {
  description = "Globally unique bucket for ML artifacts"
  type        = string
}

variable "admin_cidrs" {
  description = "CIDR ranges allowed to access Kubernetes API"
  type        = list(string)
}

variable "labels" {
  description = "Additional labels for all resources"
  type        = map(string)
  default     = {}
}