variable "name" {
  description = "Base name for storage resources"
  type        = string
  default     = "credit-scoring"
}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
  sensitive   = true
}

variable "environment" {
  description = "Deployment environment"
  type        = string

  validation {
    condition = contains(
      ["staging", "production"],
      var.environment
    )
    error_message = "Environment must be staging or production."
  }
}

variable "bucket_name" {
  description = "Globally unique Object Storage bucket name"
  type        = string

  validation {
    condition = can(
      regex(
        "^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$",
        var.bucket_name
      )
    )
    error_message = <<-EOT
      Bucket name must contain 3-63 lowercase letters,
      numbers, or hyphens.
    EOT
  }
}

variable "force_destroy" {
  description = "Allow bucket deletion with stored objects"
  type        = bool
  default     = false
}

variable "labels" {
  description = "Additional labels for cloud resources"
  type        = map(string)
  default     = {}
}