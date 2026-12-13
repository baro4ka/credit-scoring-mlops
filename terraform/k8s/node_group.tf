resource "yandex_kubernetes_node_group" "cpu" {
  name       = "cpu-nodes"
  cluster_id = yandex_kubernetes_cluster.main.id
  version    = var.k8s_version
  labels     = { project = "credit-scoring" }

  instance_template {
    platform_id = "standard-v3" # standard-v2 — нет ресурсов в ru-central1-a (36 мин аллокации), переключаюсь на v3

    network_interface {
      subnet_ids         = [var.subnet_ids["app-a"]] # ru-central1-a (доступна для VM, проверено пользователем)
      security_group_ids = [var.sg_worker_id, var.sg_internal_id]
      nat                = true
    }

    resources {
      cores         = var.cpu_cores
      memory        = var.cpu_memory
      core_fraction = 100
    }

    boot_disk {
      size = 30 # K8s node group min = 30 ГБ, квота SSD поднята до 40 ГБ
      type = "network-ssd"
    }

    container_runtime {
      type = "containerd"
    }

    scheduling_policy {
      preemptible = true # эфемерный запуск (дешевле в 2-3 раза)
    }
  }

  node_labels = {
    node-pool = "cpu"
  }

  scale_policy {
    auto_scale {
      initial = 1 # эфемерный запуск: 1 нода (дешевле)
      min     = 1
      max     = 3
    }
  }

  allocation_policy {
    location {
      zone = "ru-central1-a" # ru-central1-a (доступна для VM, проверено пользователем)
    }
  }
}

# GPU node group — перенесён в node_group_gpu.tf.disabled (platform для GPU L4
# не определяется через API; CPU-ноды покрывают все развёртываемые ворклоады).

output "cpu_node_group_id" {
  value = yandex_kubernetes_node_group.cpu.id
}
