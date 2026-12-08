variable "cloud_id" {
  type = string
}

variable "folder_id" {
  type = string
}

variable "service_account_key" {
  type      = string
  sensitive = true
}

variable "s3_access_key" {
  type      = string
  sensitive = true
}

variable "s3_secret_key" {
  type      = string
  sensitive = true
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
  default = 3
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
