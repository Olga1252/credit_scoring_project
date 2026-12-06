resource "yandex_vpc_security_group" "cluster_nodes" {
  name        = "${var.name}-${var.environment}-cluster-nodes"
  description = "Shared traffic between Kubernetes master and nodes"
  network_id  = var.network_id
  labels      = local.common_labels

  ingress {
    description       = "Network load balancer health checks"
    from_port         = 0
    to_port           = 65535
    protocol          = "TCP"
    predefined_target = "loadbalancer_healthchecks"
  }

  ingress {
    description       = "Traffic between master and worker nodes"
    from_port         = 0
    to_port           = 65535
    protocol          = "ANY"
    predefined_target = "self_security_group"
  }

  ingress {
    description = "ICMP health checks from private networks"
    protocol    = "ICMP"

    v4_cidr_blocks = [
      "10.0.0.0/8",
      "172.16.0.0/12",
      "192.168.0.0/16",
    ]
  }

  egress {
    description       = "Traffic between master and worker nodes"
    from_port         = 0
    to_port           = 65535
    protocol          = "ANY"
    predefined_target = "self_security_group"
  }
}

resource "yandex_vpc_security_group" "cluster_api" {
  name        = "${var.name}-${var.environment}-cluster-api"
  description = "Access to Kubernetes control plane"
  network_id  = var.network_id
  labels      = local.common_labels

  ingress {
    description    = "Kubernetes API HTTPS access"
    port           = 443
    protocol       = "TCP"
    v4_cidr_blocks = var.admin_cidrs
  }

  ingress {
    description    = "Kubernetes API direct access"
    port           = 6443
    protocol       = "TCP"
    v4_cidr_blocks = var.admin_cidrs
  }

  egress {
    description    = "Control plane to metric-server"
    port           = 4443
    protocol       = "TCP"
    v4_cidr_blocks = [var.cluster_ipv4_range]
  }

  egress {
    description    = "NTP time synchronization"
    port           = 123
    protocol       = "UDP"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_vpc_security_group" "node_traffic" {
  name        = "${var.name}-${var.environment}-node-traffic"
  description = "Traffic for Kubernetes pods and services"
  network_id  = var.network_id
  labels      = local.common_labels

  ingress {
    description = "Traffic between pods and Kubernetes services"
    from_port   = 0
    to_port     = 65535
    protocol    = "ANY"

    v4_cidr_blocks = [
      var.cluster_ipv4_range,
      var.service_ipv4_range,
    ]
  }

  egress {
    description    = "Worker node access to external resources"
    from_port      = 0
    to_port        = 65535
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_vpc_security_group" "public_services" {
  name        = "${var.name}-${var.environment}-public-services"
  description = "Public access to Kubernetes NodePort services"
  network_id  = var.network_id
  labels      = local.common_labels

  ingress {
    description    = "Public access to Kubernetes services"
    from_port      = 30000
    to_port        = 32767
    protocol       = "TCP"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}