resource "yc_iam_service_account" "k8s" {
  name      = "credit-scoring-k8s"
  folder_id = var.folder_id
  description = "Service account for K8s cluster"
}

resource "yc_iam_service_account_key" "k8s" {
  service_account_id = yc_iam_service_account.k8s.id
}

data "yc_resource_manager_folder" "current" {
  id = var.folder_id
}

resource "yc_kubernetes_cluster" "sa_binding" {
  # Note: SA binding is done via yc_kubernetes_cluster master.0.service_account_id
  # This is a placeholder for the SA resource
  count = 0
}

output "sa_id" {
  value = yc_iam_service_account.k8s.id
}

output "sa_key" {
  value     = yc_iam_service_account_key.k8s.iam_key
  sensitive = true
}
