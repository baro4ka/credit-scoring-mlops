resource "yandex_vpc_security_group" "internal" {
  name        = "credit-scoring-internal"
  network_id  = yandex_vpc_network.main.id
  description = "Internal traffic between K8s master and worker nodes"

  ingress {
    protocol       = "ICMP"
    v4_cidr_blocks = ["10.0.0.0/8"]
  }
  ingress {
    protocol       = "TCP"
    port           = 443
    v4_cidr_blocks = ["10.0.0.0/8"]
  }
  ingress {
    protocol       = "TCP"
    port           = 10250
    v4_cidr_blocks = ["10.0.0.0/8"]
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_vpc_security_group" "k8_master" {
  name        = "credit-scoring-k8s-master"
  network_id  = yandex_vpc_network.main.id
  description = "K8s master node access (port 443 from whitelist only)"

  dynamic "ingress" {
    for_each = var.whitelist_for_masters
    content {
      protocol       = "TCP"
      port           = 443
      v4_cidr_blocks = [ingress.value]
    }
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_vpc_security_group" "k8_worker" {
  name        = "credit-scoring-k8s-worker"
  network_id  = yandex_vpc_network.main.id
  description = "K8s worker nodes (HTTP/HTTPS from Ingress)"

  ingress {
    protocol       = "TCP"
    port           = 80
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    protocol       = "TCP"
    port           = 443
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    protocol       = "TCP"
    port           = 8000
    v4_cidr_blocks = ["10.0.0.0/8"]
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

output "sg_internal_id" {
  value = yandex_vpc_security_group.internal.id
}

output "sg_master_id" {
  value = yandex_vpc_security_group.k8_master.id
}

output "sg_worker_id" {
  value = yandex_vpc_security_group.k8_worker.id
}
