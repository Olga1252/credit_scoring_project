variable "name" {
  description = "Base name for Kubernetes resources"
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

variable "network_id" {
  description = "VPC network ID"
  type        = string
}

variable "master_locations" {
  description = "Master locations: one for staging or three for HA"

  type = list(
    object({
      zone      = string
      subnet_id = string
    })
  )

  validation {
    condition = contains(
      [1, 3],
      length(var.master_locations)
    )
    error_message = <<-EOT
      Master locations must contain one location
      for a zonal cluster or three for HA.
    EOT
  }
}

variable "node_subnet_ids" {
  description = "Subnet IDs for Kubernetes worker nodes"
  type        = list(string)
}
variable "node_zones" {
  description = "Availability zones for node groups"
  type        = list(string)

  validation {
    condition     = length(var.node_zones) > 0
    error_message = "At least one node zone is required."
  }
}

variable "admin_cidrs" {
  description = "CIDR ranges allowed to access Kubernetes API"
  type        = list(string)

  validation {
    condition     = length(var.admin_cidrs) > 0
    error_message = "At least one admin CIDR is required."
  }
}

variable "kms_key_id" {
  description = "KMS key ID for Kubernetes secrets encryption"
  type        = string
  sensitive   = true
}

variable "cluster_ipv4_range" {
  description = "CIDR range for Kubernetes pods"
  type        = string
  default     = "10.96.0.0/16"
}

variable "service_ipv4_range" {
  description = "CIDR range for Kubernetes services"
  type        = string
  default     = "10.112.0.0/16"
}

variable "cpu_platform_id" {
  description = "Platform for CPU node group"
  type        = string
  default     = "standard-v3"
}

variable "cpu_cores" {
  description = "CPU cores per worker node"
  type        = number
  default     = 2
}

variable "cpu_memory" {
  description = "Memory in GB per CPU worker node"
  type        = number
  default     = 4
}

variable "cpu_min_nodes" {
  description = "Minimum CPU worker nodes"
  type        = number
  default     = 2
}

variable "cpu_initial_nodes" {
  description = "Initial CPU worker nodes"
  type        = number
  default     = 2
}

variable "cpu_max_nodes" {
  description = "Maximum CPU worker nodes"
  type        = number
  default     = 6
}

variable "enable_gpu_nodes" {
  description = "Create an optional GPU node group"
  type        = bool
  default     = false
}

variable "gpu_platform_id" {
  description = "Platform for GPU node group"
  type        = string
  default     = "standard-v3-t4"
}

variable "labels" {
  description = "Additional labels for cloud resources"
  type        = map(string)
  default     = {}
}
variable "log_group_id" {
  description = "Cloud Logging group ID for Kubernetes logs"
  type        = string
}