variable "name" {
  description = "Base name of the VPC resources"
  type        = string
  default     = "credit-scoring"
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

variable "subnets" {
  description = "Map of subnets to create"

  type = map(
    object({
      zone           = string
      v4_cidr_blocks = list(string)
    })
  )

  validation {
    condition     = length(var.subnets) > 0
    error_message = "At least one subnet must be configured."
  }
}

variable "labels" {
  description = "Additional labels for cloud resources"
  type        = map(string)
  default     = {}
}