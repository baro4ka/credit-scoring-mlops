resource "yandex_kubernetes_cluster" "main" {
  name       = "credit-scoring-k8s"
  network_id = var.network_id
  labels     = { project = "credit-scoring" }

  service_account_id      = var.k8s_provisioner_sa_id
  node_service_account_id = var.k8s_node_sa_id

  master {
    version = var.k8s_version
    zonal {
      zone      = "ru-central1-d"
      subnet_id = var.subnet_ids["app-d"]
    }
    security_group_ids = [var.sg_master_id]
    public_ip          = true
  }

  timeouts {
    create = "20m"
    update = "20m"
    delete = "20m"
  }
}

output "cluster_id" {
  value = yandex_kubernetes_cluster.main.id
}

output "cluster_endpoint" {
  value = yandex_kubernetes_cluster.main.master[0].external_v4_endpoint
}

output "cluster_ca_data" {
  value     = yandex_kubernetes_cluster.main.master[0].cluster_ca_certificate
  sensitive = true
}

output "cluster_server" {
  value = yandex_kubernetes_cluster.main.master[0].external_v4_endpoint
}
