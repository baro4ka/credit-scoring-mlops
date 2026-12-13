variable "cloud_id" {
  type = string
}

variable "folder_id" {
  type = string
}

variable "k8s_provisioner_sa_id" {
  type        = string
  description = "SA ID for K8s cluster provisioning (editor on folder)"
}

variable "k8s_node_sa_id" {
  type        = string
  description = "SA ID for K8s worker nodes (registry access)"
}

variable "network_id" {
  type        = string
  description = "VPC network ID (from network module)"
}

variable "subnet_ids" {
  type        = map(string)
  description = "Subnet IDs by name (from network module)"
}

variable "sg_master_id" {
  type        = string
  description = "K8s master security group ID (from network module output sg_master_id)"
}

variable "sg_worker_id" {
  type        = string
  description = "K8s worker security group ID (from network module output sg_worker_id)"
}

variable "sg_internal_id" {
  type        = string
  description = "Internal security group ID (from network module output sg_internal_id)"
}

variable "k8s_version" {
  type    = string
  default = "1.30"
}

variable "cpu_node_count" {
  type    = number
  default = 2
}

variable "cpu_cores" {
  type    = number
  default = 4
}

variable "cpu_memory" {
  type    = number
  default = 16
}

variable "gpu_node_count" {
  type    = number
  default = 1
}

variable "gpu_type" {
  type    = string
  default = "l4"
}

variable "gpu_cores" {
  type    = number
  default = 8
}

variable "gpu_memory" {
  type    = number
  default = 32
}
