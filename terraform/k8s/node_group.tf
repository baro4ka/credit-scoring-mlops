resource "yandex_kubernetes_node_group" "cpu" {
  name       = "cpu-nodes"
  cluster_id = yandex_kubernetes_cluster.main.id
  version    = var.k8s_version
  labels     = { project = "credit-scoring" }

  instance_template {
    platform_id = "standard-v3"

    network_interface {
      subnet_ids         = [var.subnet_ids["app-d"]]
      security_group_ids = [var.sg_worker_id, var.sg_internal_id]
      nat                = true
    }

    resources {
      cores         = 2
      memory        = 4
      core_fraction = 100
    }

    boot_disk {
      size = 30
      type = "network-ssd"
    }

    container_runtime {
      type = "containerd"
    }

    scheduling_policy {
      preemptible = false
    }
  }

  node_labels = {
    node-pool = "cpu"
  }

  scale_policy {
    auto_scale {
      initial = 1
      min     = 1
      max     = 2
    }
  }

  allocation_policy {
    location {
      zone = "ru-central1-d"
    }
  }

  timeouts {
    create = "20m"
    update = "20m"
    delete = "20m"
  }
}

# GPU node group — перенесён в node_group_gpu.tf.disabled (platform для GPU L4
# не определяется через API; CPU-ноды покрывают все развёртываемые ворклоады).

output "cpu_node_group_id" {
  value = yandex_kubernetes_node_group.cpu.id
}
