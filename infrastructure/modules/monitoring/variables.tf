variable "name" {
  description = "Base name for monitoring resources"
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

variable "retention_period" {
  description = "Cloud Logging retention period"
  type        = string
  default     = "168h"
}

variable "labels" {
  description = "Additional labels for monitoring resources"
  type        = map(string)
  default     = {}
}