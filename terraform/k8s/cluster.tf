resource "yc_kubernetes_cluster" "main" {
  name     = "credit-scoring-k8s"
  network_id    = var.network_id
  subnet_ids    = values(var.subnet_ids)
  labels      = { project = "credit-scoring" }

  master {
    version = var.k8s_version
    network {
      subnet_id            = var.subnet_ids["app-a"]
      address              = "10.0.1.2/24"
      security_group_ids   = [var.sg_master_id]
    }
  }

  network_policy {
    load_balancer = "INTERNAL"
  }
}

output "cluster_id" {
  value = yc_kubernetes_cluster.main.id
}

output "cluster_endpoint" {
  value = yc_kubernetes_cluster.main.endpoint
}

output "cluster_ca_data" {
  value     = yc_kubernetes_cluster.main.master.0.ca_data
  sensitive = true
}

output "cluster_server" {
  value = yc_kubernetes_cluster.main.endpoint
}
