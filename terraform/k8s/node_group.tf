resource "yc_kubernetes_node_group" "cpu" {
  name               = "cpu-nodes"
  cluster            = yc_kubernetes_cluster.main.id
  subnet_ids         = [var.subnet_ids["app-a"], var.subnet_ids["app-b"]]
  security_group_ids = [var.sg_worker_id, var.sg_internal_id]
  size               = var.cpu_node_count
  labels             = { project = "credit-scoring" }

  instance_spec {
    resource_spec {
      cores         = var.cpu_cores
      memory        = var.cpu_memory
      core_fraction = 100
    }
    boot_disk_spec {
      size = 100
      type = "network-ssd"
    }
  }

  node_labels = {
    node-pool = "cpu"
  }

  autoscaling {
    min_nodes = 2
    max_nodes = 10
  }
}

resource "yc_kubernetes_node_group" "gpu" {
  name               = "gpu-nodes"
  cluster            = yc_kubernetes_cluster.main.id
  subnet_ids         = [var.subnet_ids["gpu-a"]]
  security_group_ids = [var.sg_worker_id, var.sg_internal_id]
  size               = var.gpu_node_count
  labels             = { project = "credit-scoring" }

  instance_spec {
    resource_spec {
      cores  = var.gpu_cores
      memory = var.gpu_memory
    }
    gpu_spec {
      count = 1
      type  = var.gpu_type
    }
    boot_disk_spec {
      size = 200
      type = "network-ssd"
    }
  }

  node_labels = {
    node-pool = "gpu"
  }
}

output "cpu_node_group_id" {
  value = yc_kubernetes_node_group.cpu.id
}

output "gpu_node_group_id" {
  value = yc_kubernetes_node_group.gpu.id
}
