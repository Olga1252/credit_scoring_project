output "network_id" {
  description = "ID of the created VPC network"
  value       = yandex_vpc_network.this.id
}

output "subnet_ids" {
  description = "Map of created subnet IDs"

  value = {
    for name, subnet in yandex_vpc_subnet.this :
    name => subnet.id
  }
}

output "subnet_zones" {
  description = "Map of subnet availability zones"

  value = {
    for name, subnet in yandex_vpc_subnet.this :
    name => subnet.zone
  }
}

output "subnet_cidrs" {
  description = "Map of subnet CIDR blocks"

  value = {
    for name, subnet in yandex_vpc_subnet.this :
    name => subnet.v4_cidr_blocks
  }
}